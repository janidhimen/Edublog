import json
import time
import types

import anthropic
import httpx2
import pytest
from fastapi.testclient import TestClient

from app import collector, config, db, main, reader, tutor

ROW = """<tr><td></td><td><div class="cp-title"> Exam &amp; Fee </div></td>
<td><a href="/file/{f}.pdf">x</a></td><td>EXAM SECTION</td><td>Permanent</td><td>{no}</td><td>C</td><td>E</td>
<td>2026-12-07</td></tr>"""
PAGE = ("<table>" + ROW.format(f="a", no="1/2026") + ROW.format(f="b", no="2/2026") + "</table>").encode()
CODE = {"X-Class-Code": "class"}
STAFF = {"auth": ("staff", "secret"), "headers": {"X-Requested-With": "pilot-admin"}}
SESSION = "s" * 20
NOTES = {"summary_en": "Pay by 5 January.", "summary_gu": "ગુજરાતી", "details_en": "Fee Rs 500", "key_dates": ""}


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    for key, value in {"DATA_DIR": tmp_path, "CLASS_CODE": "class", "ADMIN_PASSWORD": "secret",
                       "CHECK_EVERY_HOURS": 0, "PER_STUDENT": 2, "PER_DAY": 3}.items():
        monkeypatch.setattr(config, key, value)


@pytest.fixture
def web():
    with TestClient(main.app) as client:
        yield client


def site(url):
    return PAGE if url == collector.LIST_URL else b"%PDF-1.4 " + url.encode()


def fake_ai(*replies):
    """A real SDK client whose network layer returns prepared replies; .sent records the requests."""
    sent, queue = [], list(replies)

    def handle(request):
        sent.append(json.loads(request.content))
        content, stop = queue.pop(0)
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": config.MODEL, "content": content,
            "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}})

    client = anthropic.Anthropic(api_key="test", max_retries=0,
                                 http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handle)))
    return types.SimpleNamespace(client=client, sent=sent)


def use(name, args, id="t1"):
    return [{"type": "tool_use", "id": id, "name": name, "input": args}], "tool_use"


def say(text):
    return [{"type": "text", "text": text}], "end_turn"


def test_collect_once_and_keep_circular_date():
    assert collector.collect(site, 0) == 2
    assert collector.collect(site, 0) == 0
    with db.connect() as con:
        row = con.execute("SELECT * FROM circulars WHERE number='1/2026'").fetchone()
    assert (row["title"], row["issued_on"], row["status"]) == ("Exam & Fee", "2026-12-07", "new")
    assert collector.pdf_path(row["sha256"]).exists()


def test_layout_change_is_reported_not_silent():
    with pytest.raises(collector.CollectError):
        collector.collect(lambda url: b"<html>new design</html>", 0)
    with db.connect() as con:
        assert con.execute("SELECT ok FROM checks").fetchone()["ok"] == 0


def test_links_to_other_sites_are_ignored():
    with pytest.raises(collector.CollectError):
        collector.parse_list(PAGE.decode().replace("/file/", "https://evil.example/"))


def test_reader_only_drafts(monkeypatch):
    collector.collect(site, 0)
    notes = reader.Notes(**NOTES, unclear="Stamp illegible")
    monkeypatch.setattr(reader, "read_pdf", lambda client, row, pdf: notes)
    assert reader.read_new(object()) == 2
    with db.connect() as con:
        assert {r["status"] for r in con.execute("SELECT status FROM circulars")} == {"draft"}
    assert "None approved yet" in tutor.system_prompt()


def test_only_approved_circulars_reach_students(web):
    collector.collect(site, 0)
    assert web.post("/admin/circulars/1", json={"status": "approved", **NOTES}, **STAFF).status_code == 200
    prompt = tutor.system_prompt()
    assert "1/2026" in prompt and "2/2026" not in prompt
    ai = fake_ai(([*use("read_circular", {"circular_id": 1})[0],
                   *use("read_circular", {"circular_id": 2}, "t2")[0]], "tool_use"), say("Pay by 5 January."))
    out = tutor.answer("Fee?", [], ai.client)
    assert [s["number"] for s in out["sources"]] == ["1/2026"]
    good, bad = ai.sent[1]["messages"][-1]["content"]
    assert "Fee Rs 500" in json.dumps(good) and bad["is_error"]


def test_calculator_runs_through_the_ai_loop():
    ai = fake_ai(use("capm", {"risk_free": 6, "beta": 1.2, "market_return": 14}), say("15.6%"))
    assert tutor.answer("CAPM?", [("q", "a")], ai.client)["text"] == "15.6%"
    assert "15.6" in json.dumps(ai.sent[1]["messages"][-1])
    names = {t["name"] for t in ai.sent[0]["tools"]}
    assert set(tutor.CALCULATORS) | {"read_circular", "refer_to_office"} == names


def test_referral_and_refusal():
    out = tutor.answer("Hours?", [], fake_ai(use("refer_to_office", {"topic": "office hours"}), say("Ask")).client)
    assert out["referred"] == "office hours"
    with pytest.raises(tutor.Unavailable):
        tutor.answer("x", [], fake_ai(([], "refusal")).client)


def test_ask_needs_code_and_respects_limits(web, monkeypatch):
    seen = []

    def fake(question, history):
        seen.append(history)
        return {"text": "ok", "sources": [], "referred": ""}

    monkeypatch.setattr(tutor, "answer", fake)
    body = {"session": SESSION, "question": "What is NAV?"}
    assert web.post("/api/ask", json=body).status_code == 401
    codes = [web.post("/api/ask", json=body, headers=CODE).status_code for _ in range(3)]
    assert codes == [200, 200, 429] and seen == [[], [("What is NAV?", "ok")]]
    other = [web.post("/api/ask", json={**body, "session": "t" * 20}, headers=CODE).status_code for _ in range(2)]
    assert other == [200, 429]  # class-wide limit of 3


def test_everything_is_closed_until_configured(web, monkeypatch):
    monkeypatch.setattr(config, "CLASS_CODE", "")
    monkeypatch.setattr(config, "ADMIN_PASSWORD", "")
    assert web.post("/api/check-code", headers={"X-Class-Code": ""}).status_code == 401
    assert web.get("/admin", auth=("a", "")).status_code == 401


def test_staff_actions_need_login_and_page(web):
    body = {"status": "approved", **NOTES}
    assert web.get("/admin/data").status_code == 401
    assert web.post("/admin/circulars/1", json=body, auth=("a", "secret")).status_code == 403
    assert web.post("/admin/circulars/99", json=body, **STAFF).status_code == 404
    assert web.post("/admin/circulars/1", json={**body, "summary_en": " "}, **STAFF).status_code == 422


def test_missing_key_gives_a_polite_message(web, monkeypatch):
    def fail(*a, **k):
        raise tutor.Unavailable("The assistant is not available right now.")
    monkeypatch.setattr(tutor, "answer", fail)
    r = web.post("/api/ask", json={"session": SESSION, "question": "Hi there"}, headers=CODE)
    assert r.status_code == 503 and "not available" in r.json()["detail"]


def test_manual_check_runs_in_background(web, monkeypatch):
    monkeypatch.setattr(collector, "collect", lambda: 2)
    monkeypatch.setattr(reader, "read_new", lambda: 1)
    assert web.post("/admin/check", **STAFF).json() == {"started": True}
    for _ in range(50):
        data = web.get("/admin/data", auth=("a", "secret")).json()
        if data["check_note"] and not data["checking"]:
            break
        time.sleep(0.02)
    assert data["check_note"].startswith("2 new circulars found, 1 read")

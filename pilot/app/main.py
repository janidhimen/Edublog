"""Web server:  uvicorn app.main:app"""
import asyncio
import hmac
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import anthropic
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import collector, config, db, reader, tutor

log = logging.getLogger("pilot")
STATIC = Path(__file__).parent / "static"
_checking = asyncio.Lock()
_manual: dict = {"task": None, "note": ""}  # the check started from the review page


async def check_now() -> str:
    """Look for new circulars, then have the AI draft notes. Nothing is published without staff approval."""
    async with _checking:
        try:
            added = await asyncio.to_thread(collector.collect)
        except collector.CollectError as exc:
            return f"The university website could not be checked: {exc}"
        try:
            read = await asyncio.to_thread(reader.read_new)
        except (anthropic.AnthropicError, TypeError):
            log.exception("reading circulars failed")
            return f"{added} new circulars saved, but the AI could not read them. Check the API key."
        return f"{added} new circulars found, {read} read and waiting for review."


async def _schedule():
    while True:
        try:
            log.info(await check_now())
        except Exception:  # keep the daily check alive whatever happens
            log.exception("scheduled check failed")
        await asyncio.sleep(config.CHECK_EVERY_HOURS * 3600)


@asynccontextmanager
async def lifespan(_app):
    task = asyncio.create_task(_schedule()) if config.CHECK_EVERY_HOURS > 0 else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="BBA Study Desk pilot", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def _same(given: str, expected: str) -> bool:
    return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())


def student(x_class_code: str = Header("")):
    if not _same(x_class_code.strip(), config.CLASS_CODE):
        raise HTTPException(401, "That class code is not correct. Please ask your teacher.")


def staff(login: HTTPBasicCredentials = Depends(HTTPBasic())):
    if not _same(login.password, config.ADMIN_PASSWORD):
        raise HTTPException(401, "Wrong password", {"WWW-Authenticate": "Basic"})


def staff_action(x_requested_with: str = Header(""), _=Depends(staff)):
    if x_requested_with != "pilot-admin":  # blocks other websites from acting as signed-in staff
        raise HTTPException(403, "Please use the review page")


class Ask(BaseModel):
    session: str = Field(pattern=r"^[A-Za-z0-9-]{16,64}$")
    question: str = Field(min_length=2, max_length=4000)


class Feedback(BaseModel):
    session: str
    id: int
    helpful: bool


class Review(BaseModel):
    status: str = Field(pattern="^(approved|hidden|draft)$")
    summary_en: str = Field(max_length=5000)
    summary_gu: str = Field(max_length=5000)
    details_en: str = Field(max_length=40000)
    key_dates: str = Field(max_length=5000)


@app.get("/api/syllabus")
def syllabus():
    return FileResponse(config.CONTENT_DIR / "syllabus.json", media_type="application/json")


@app.post("/api/check-code", dependencies=[Depends(student)])
def check_code():
    return {"ok": True}


@app.post("/api/ask", dependencies=[Depends(student)])
def ask(body: Ask):
    question = body.question.strip()
    if len(question) < 2:
        raise HTTPException(422, "Please type a question.")
    with db.connect() as con:
        con.execute("BEGIN IMMEDIATE")  # count and reserve together, so limits hold under load
        today = "FROM messages WHERE created_at >= date('now')"
        if con.execute(f"SELECT COUNT(*) {today}").fetchone()[0] >= config.PER_DAY:
            raise HTTPException(429, "The class has used all its questions for today. Please come back tomorrow.")
        if con.execute(f"SELECT COUNT(*) {today} AND session=?", (body.session,)).fetchone()[0] >= config.PER_STUDENT:
            raise HTTPException(429, "You have used all your questions for today. Please come back tomorrow.")
        history = con.execute("SELECT question,answer FROM messages WHERE session=? AND answer<>''"
                              " ORDER BY id DESC LIMIT 12", (body.session,)).fetchall()
        row = con.execute("INSERT INTO messages(session,question) VALUES(?,?)", (body.session, question)).lastrowid
    try:
        result = tutor.answer(question, [(h["question"], h["answer"]) for h in reversed(history)])
    except tutor.Unavailable as exc:
        log.warning("no answer: %s", exc.__cause__ or exc)
        raise HTTPException(503, str(exc)) from exc
    with db.connect() as con:
        con.execute("UPDATE messages SET answer=?, referred=? WHERE id=?", (result["text"], result["referred"], row))
    return {"id": row, "text": result["text"], "sources": result["sources"], "referred": bool(result["referred"])}


@app.post("/api/feedback", dependencies=[Depends(student)])
def feedback(body: Feedback):
    with db.connect() as con:
        con.execute("UPDATE messages SET helpful=? WHERE id=? AND session=?", (body.helpful, body.id, body.session))
    return {"ok": True}


@app.get("/admin", dependencies=[Depends(staff)])
def admin_page():
    return FileResponse(STATIC / "admin.html")


@app.get("/admin/data", dependencies=[Depends(staff)])
def admin_data():
    with db.connect() as con:
        circulars = con.execute("SELECT * FROM circulars ORDER BY issued_on DESC, id DESC").fetchall()
        check = con.execute("SELECT * FROM checks ORDER BY id DESC LIMIT 1").fetchone()
        stats = con.execute("SELECT COUNT(*) asked, COUNT(DISTINCT session) students, SUM(answer='') failed,"
                            " SUM(helpful=1) helpful, SUM(helpful=0) not_helpful, SUM(referred<>'') referred"
                            " FROM messages").fetchone()
        gaps = con.execute("SELECT question,referred,helpful,created_at FROM messages"
                           " WHERE referred<>'' OR helpful=0 ORDER BY id DESC LIMIT 50").fetchall()
    return {"circulars": [dict(r) for r in circulars], "check": dict(check) if check else None,
            "checking": _checking.locked(), "check_note": _manual["note"],
            "stats": {k: stats[k] or 0 for k in stats.keys()}, "gaps": [dict(r) for r in gaps]}


@app.get("/admin/pdf/{circular_id}", dependencies=[Depends(staff)])
def admin_pdf(circular_id: int):
    with db.connect() as con:
        row = con.execute("SELECT sha256 FROM circulars WHERE id=?", (circular_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Not found")
    return FileResponse(collector.pdf_path(row["sha256"]), media_type="application/pdf")


@app.post("/admin/circulars/{circular_id}", dependencies=[Depends(staff_action)])
def review(circular_id: int, body: Review):
    if body.status == "approved" and not (body.summary_en.strip() and body.details_en.strip()):
        raise HTTPException(422, "Write the English summary and details before approving.")
    with db.connect() as con:
        changed = con.execute(
            "UPDATE circulars SET status=:status, summary_en=:summary_en, summary_gu=:summary_gu,"
            " details_en=:details_en, key_dates=:key_dates, reviewed_at=CURRENT_TIMESTAMP WHERE id=:id",
            {**body.model_dump(), "id": circular_id}).rowcount
    if not changed:
        raise HTTPException(404, "Not found")
    return {"ok": True}


@app.post("/admin/check", dependencies=[Depends(staff_action)])
async def admin_check():
    """Start a check and return at once: the university site and the AI can take minutes."""
    if not _checking.locked() and (_manual["task"] is None or _manual["task"].done()):
        async def run():
            try:
                _manual["note"] = await check_now()
            except Exception:
                log.exception("manual check failed")
                _manual["note"] = "The check stopped because of an unexpected error. See the server log."
        _manual.update(note="", task=asyncio.create_task(run()))
    return {"started": True}


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")

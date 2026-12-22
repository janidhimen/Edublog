"""Finds new circulars on the university website and stores the PDFs.

Run by hand:  python -m app.collector
"""
import hashlib
import html
import re
import time
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

from . import config, db

HOST = "www.vnsgu.ac.in"
LIST_URL = f"https://{HOST}/circulars"
MAX_PDF = 20 * 1024 * 1024


class CollectError(RuntimeError):
    pass


def fetch(url: str, limit: int = MAX_PDF) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "StudentCircularReader/1.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        if urlparse(response.geturl()).hostname not in (HOST, "vnsgu.ac.in"):
            raise CollectError("The university site redirected to another website")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise CollectError("File is too large")
    return data


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def parse_list(page: str) -> list[dict]:
    """Read the circulars table. The date is the circular's own date, never the upload date."""
    found = []
    for row in re.findall(r"<tr\b.*?</tr>", page, re.S | re.I):
        link = re.search(r'href="([^"]+\.pdf)"', row, re.I)
        title = re.search(r'class="cp-title"[^>]*>(.*?)</div>', row, re.S)
        cells = [_text(c) for c in re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)]
        if not (link and title and len(cells) >= 9):
            continue
        url = urljoin(LIST_URL, html.unescape(link.group(1)))
        issued = cells[8]
        if urlparse(url).hostname != HOST or not re.fullmatch(r"\d{4}-\d\d-\d\d", issued):
            continue
        found.append({"url": url, "title": _text(title.group(1)), "number": cells[5],
                      "issued_on": issued, "section": cells[3]})
    if not found:
        raise CollectError("No circulars found: the university page may have changed its layout")
    return found


def pdf_path(sha256: str) -> Path:
    return config.DATA_DIR / "pdf" / f"{sha256}.pdf"


def collect(get=fetch, pause: float = 1.0) -> int:
    """Store circulars not seen before and return how many were added."""
    added, failed = 0, []
    try:
        listed = parse_list(get(LIST_URL).decode("utf-8", "replace"))
        with db.connect() as con:
            known = {r["url"] for r in con.execute("SELECT url FROM circulars")}
        for item in listed:
            if item["url"] in known:
                continue
            try:
                data = get(item["url"])
                if not data.startswith(b"%PDF"):
                    raise CollectError("not a PDF")
            except (OSError, CollectError) as exc:
                failed.append(f"{item['number']}: {exc}")
                continue
            digest = hashlib.sha256(data).hexdigest()
            pdf_path(digest).parent.mkdir(parents=True, exist_ok=True)
            pdf_path(digest).write_bytes(data)
            with db.connect() as con:
                con.execute(
                    "INSERT OR IGNORE INTO circulars(url,title,number,issued_on,section,sha256)"
                    " VALUES(:url,:title,:number,:issued_on,:section,:sha)", {**item, "sha": digest})
            added += 1
            time.sleep(pause)
    except (OSError, CollectError) as exc:
        _log(False, str(exc))
        raise CollectError(str(exc)) from exc
    note = f"{len(listed)} listed, {added} new"
    if failed:
        note += "; could not download " + "; ".join(failed)
    _log(not failed, note)
    return added


def _log(ok: bool, note: str) -> None:
    with db.connect() as con:
        con.execute("INSERT INTO checks(ok,note) VALUES(?,?)", (ok, note[:1000]))


if __name__ == "__main__":
    print("New circulars:", collect())

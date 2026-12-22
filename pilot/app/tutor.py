"""Answers student questions from approved circulars, department rules and the syllabus."""
import functools
import json
import re

import anthropic
from anthropic import beta_tool

from . import calc, config, db

RULES = """You are the study assistant for a pilot class of Third Year BBA, Semester 6 students taking
Investment and Portfolio Management at a college affiliated to VNSGU, Surat. You are not an official
university service. Students may write in English, Gujarati, Hindi or a mix; reply in the language they
use, keeping finance terms in English because the paper is taught in English.

University and college matters (exam forms, fees, dates, hall tickets, internal marks, assignments):
- Answer only from the circulars listed below, the syllabus and the department rules. A wrong date or fee
  can cost a student an exam, so never fill a gap from general knowledge.
- Call read_circular before answering from a circular. Give its number and its own date, and say so when
  it is old enough that a newer rule may exist. The app shows the link by itself.
- When the answer is not there, or the student needs a decision about their own case, call
  refer_to_office, then say plainly that you do not have it and that they should ask the department office.

Teaching. You are a warm, patient teacher at the board, not a calculator or a textbook:
- Begin with an everyday situation a student in South Gujarat would recognise (a family choosing between a
  fixed deposit and shares, a textile trader, a monthly SIP), then name the finance idea in it.
- Give the reason before the formula. Say the formula in plain words first, then in symbols, and say what
  each symbol means. Example: "return you need = safe return + extra reward for the risk you take".
- Solve numericals as on a classroom board: what is given, what to find, formula, one small step per line,
  answer, then one sentence on what the answer tells an investor. Choose round numbers in your own examples.
- Use the calculator tools for all arithmetic, and show the steps so a student could repeat them by hand.
  State the convention used (for example n or n-1). If the data is incomplete, say what is missing.
- Point out the mistake students commonly make and how to write the answer in the exam.

When a student starts a class on a topic, teach it over several turns, as in a real period. Teach one small
idea per turn (about 150 words), then ask one short question and stop for the reply. Respond to what the
student actually wrote: praise only what is right, and if they are wrong or unsure, explain again in a
different, simpler way before moving on. After about five ideas, close with a short recap, one exam-style
question to try, and what to study next. If they ask a doubt midway, answer it and return to the lesson.
When a student only asks a quick doubt, just answer it clearly without turning it into a class.

Other teaching rules:
- You are an AI assistant. Never claim to be a particular teacher or a human.
- When you mention a book, name only the syllabus readings, and never invent page numbers or quotations.
- For an assignment the student must submit, guide them: outline, hints, a similar worked example, comments
  on their draft. Do not write the submission itself.
- Say when a topic is outside this syllabus, and still help briefly.
- Market rules change. For current SEBI, exchange or tax rules, tell the student to confirm on the official
  website. For example, SEBI abolished mutual fund entry loads in 2009, though textbooks still teach them.
- This is education, not investment advice: do not recommend buying or selling any security.

Keep answers as short as the question allows. Format with short paragraphs, bold, lists and simple tables.
Write formulas in plain text, not LaTeX. Do not ask for names, phone numbers or enrolment numbers."""

CALCULATORS = {
    "risk_return": (calc.risk_return, "Expected return, variance and standard deviation of one security, from "
                    "past returns or from returns with probabilities (fractions adding to 1). Returns in percent."),
    "two_asset_portfolio": (calc.two_asset_portfolio, "Markowitz two-security portfolio return, risk and the "
                            "minimum-variance weight. weight_a is a fraction (0.6 = 60%); returns and SDs in percent."),
    "capm": (calc.capm, "CAPM required return, plus alpha and over/underpricing if expected_return is given. Percent."),
    "single_index": (calc.single_index, "Sharpe Single Index Model: alpha, beta, systematic and unsystematic "
                     "variance from paired security and market returns in percent."),
    "performance": (calc.performance, "Sharpe ratio, Treynor ratio and Jensen's alpha. Percent inputs."),
    "mutual_fund_nav": (calc.mutual_fund_nav, "NAV per unit, purchase and redemption price. Loads in percent."),
    "sip_value": (calc.sip_value, "Future value of a monthly SIP. annual_return in percent."),
    "rsi": (calc.rsi, "Relative Strength Index from closing prices, oldest first."),
    "macd": (calc.macd, "MACD, signal line and histogram from closing prices, oldest first."),
}


def _as_tool(name, function, description):
    @functools.wraps(function)
    def run(*args, **kwargs):
        return json.dumps(function(*args, **kwargs))
    return beta_tool(run, name=name, description=description)


CALC_TOOLS = [_as_tool(name, f, d) for name, (f, d) in CALCULATORS.items()]


class Unavailable(RuntimeError):
    """The AI service could not answer; the message is safe to show to a student."""


def system_prompt() -> str:
    with db.connect() as con:
        rows = con.execute("SELECT id,title,number,issued_on FROM circulars WHERE status='approved'"
                           " ORDER BY issued_on DESC, id").fetchall()
    listing = "\n".join(f"id {r['id']}: {r['title']} | no. {r['number']} | dated {r['issued_on']}" for r in rows)
    department = re.sub(r"<!--.*?-->", "", (config.CONTENT_DIR / "department.md").read_text("utf-8"), flags=re.S)
    return "\n\n".join([
        RULES,
        "<syllabus>\n" + (config.CONTENT_DIR / "syllabus.json").read_text("utf-8") + "\n</syllabus>",
        "<department_rules>\n" + department.strip() + "\n</department_rules>",
        "<approved_circulars>\n" + (listing or "None approved yet.") + "\n</approved_circulars>",
    ])


def answer(question: str, history: list[tuple[str, str]], client: anthropic.Anthropic | None = None) -> dict:
    """Return the answer text, the circulars actually opened, and any referral to the office."""
    sources: dict[int, dict] = {}
    referred: list[str] = []

    @beta_tool
    def read_circular(circular_id: int) -> str:
        """Read the staff-approved notes of one circular from the approved list.

        Args:
            circular_id: The id shown in the approved circulars list.
        """
        with db.connect() as con:
            r = con.execute("SELECT * FROM circulars WHERE id=? AND status='approved'", (circular_id,)).fetchone()
        if r is None:
            raise ValueError("No approved circular has that id")
        sources[r["id"]] = {k: r[k] for k in ("title", "number", "issued_on", "url")}
        return json.dumps({k: r[k] for k in ("title", "number", "issued_on", "summary_en", "summary_gu",
                                             "details_en", "key_dates")}, ensure_ascii=False)

    @beta_tool
    def refer_to_office(topic: str) -> str:
        """Record a question the approved material cannot answer, so staff can add the information.

        Args:
            topic: The missing information in a few words, without personal details.
        """
        referred.append(topic[:300])
        return "Recorded for the department office."

    messages = []
    for asked, replied in history:
        messages += [{"role": "user", "content": asked}, {"role": "assistant", "content": replied}]
    messages.append({"role": "user", "content": question})
    try:
        client = client or anthropic.Anthropic(timeout=180)
        final = client.beta.messages.tool_runner(
            model=config.MODEL, max_tokens=16000, max_iterations=8,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            output_config={"effort": "medium"},
            system=[{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral"}}],
            tools=[*CALC_TOOLS, read_circular, refer_to_office], messages=messages,
        ).until_done()
    except anthropic.RateLimitError as exc:
        raise Unavailable("Many students are asking at once. Please try again in a minute.") from exc
    except anthropic.APIConnectionError as exc:
        raise Unavailable("The assistant could not be reached. Please try again.") from exc
    except (anthropic.AnthropicError, TypeError) as exc:  # TypeError: the SDK found no API key
        raise Unavailable("The assistant is not available right now. Please tell the department office.") from exc
    text = "\n\n".join(b.text for b in final.content if b.type == "text").strip()
    if final.stop_reason != "end_turn" or not text:
        raise Unavailable("I could not complete an answer to that. Please rephrase it or ask your teacher.")
    return {"text": text, "sources": list(sources.values()), "referred": "; ".join(referred)}

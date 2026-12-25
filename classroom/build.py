"""Fill template.html with the syllabus and circular list:  python classroom/build.py"""
import json
from pathlib import Path

import lessons
import story

here = Path(__file__).parent
syllabus = json.loads((here.parent / "pilot/content/syllabus.json").read_text("utf-8"))
circulars = json.loads((here / "circulars.json").read_text("utf-8"))
data = json.dumps({"syllabus": syllabus, "circulars": circulars, "lessons": lessons.as_data(), "story": story.as_data()}, ensure_ascii=False).replace("<", "\\u003c")
(here / "index.html").write_text((here / "template.html").read_text("utf-8").replace("__DATA__", data), "utf-8")

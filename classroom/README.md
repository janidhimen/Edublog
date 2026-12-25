# Investment classroom (free version)

One page that runs as a Claude artifact. Questions use each student's own Claude account, so it needs no API key and
no server. It needs the `sample` (ask Claude) and `tts` (read aloud) capabilities declared on the artifact.

- Quick lessons (teach one idea, test it, repeat what was missed) are in `lessons.py`. They run without using Claude.
- The story class script is in `story.py`; its recorded clips are in `audio/` (Kokoro voice model, Apache 2.0). The voice model drops names missing from its dictionary, so check new clips by ear.
- Edit `template.html`, `lessons.py`, `circulars.json` or `../pilot/content/syllabus.json`, run `python classroom/build.py`, then publish `index.html` with the `audio` files.
- The circular list is a snapshot: titles, dates and links only. The page does not check the university site by itself.
- `../pilot` is the server version. It adds daily circular checks and staff approval, but needs a paid API key.

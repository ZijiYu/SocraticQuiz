#!/usr/bin/env python3
"""Build a self-contained quiz page from a question bank.

Usage: python3 scripts/build.py path/to/quiz.json [--out DIR]

Validates the bank, inlines any images as data URIs, injects the bank into
template/index.html and writes DIR/index.html (default: dist/<quiz id>/).
The result is one HTML file: open it locally, or publish it as an artifact.
"""
import argparse
import base64
import html
import json
import mimetypes
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import validate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template" / "index.html"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("quiz", type=Path, help="path to quiz.json")
    ap.add_argument("--out", type=Path, help="output directory (default: dist/<quiz id>)")
    args = ap.parse_args()

    try:
        data = json.loads(args.quiz.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read {args.quiz}: {e}")

    err, warn = validate(data, args.quiz.parent)
    for w in warn:
        print("warning:", w)
    if err:
        for e in err:
            print("ERROR:", e)
        sys.exit(f"{len(err)} error(s): fix {args.quiz.name} and build again")

    for q in data["questions"]:
        img = q.get("image")
        if img and not img.startswith("data:"):
            p = args.quiz.parent / img
            mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            q["image"] = f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"

    # "<" is escaped so the bank can never close the <script> element it sits in.
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = TEMPLATE.read_text(encoding="utf-8")
    if "__QUIZ_JSON__" not in page or "__QUIZ_TITLE__" not in page:
        sys.exit("template/index.html is missing its placeholders")
    page = page.replace("__QUIZ_TITLE__", html.escape(data["title"])).replace("__QUIZ_JSON__", blob)

    out = args.out or ROOT / "dist" / data["id"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")

    sections = data.get("sections") or []
    counts = ", ".join(f"{s['id']}={sum(q.get('section') == s['id'] for q in data['questions'])}" for s in sections)
    print(f"built {out / 'index.html'}: {len(data['questions'])} questions" + (f" ({counts})" if counts else ""))


if __name__ == "__main__":
    main()

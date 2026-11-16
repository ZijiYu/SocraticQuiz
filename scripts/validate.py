#!/usr/bin/env python3
"""Check a SocraticQuiz question bank (quiz.json) before it is built.

Usage: python3 scripts/validate.py path/to/quiz.json
Exit code 0 = no errors (warnings may still be printed), 1 = errors.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
# Options whose meaning depends on their position: these break when options are shuffled.
POSITIONAL = re.compile(
    r"\b(all|none|both|neither) of the above\b|\bboth [a-f] and [a-f]\b|\b[a-f] and [a-f]\b only"
    r"|以上(都|皆|均|全)|以上.{0,4}(不|都不)|[A-F]\s*和\s*[A-F]",
    re.I,
)
LATEX = re.compile(r"\$[^$\n]*\\[a-zA-Z]+[^$\n]*\$")


def validate(data, base=Path(".")):
    """Return (errors, warnings) as lists of strings."""
    err, warn = [], []

    def text(v):
        return isinstance(v, str) and v.strip() != ""

    if not isinstance(data, dict):
        return ["top level must be an object"], warn
    if not SLUG.match(str(data.get("id", ""))):
        err.append('id: required, lowercase letters, digits and hyphens (e.g. "mis-ch1-5")')
    if not text(data.get("title")):
        err.append("title: required")
    if data.get("uiLang", "en") not in ("zh", "en"):
        err.append('uiLang: must be "zh" or "en"')

    sections = data.get("sections") or []
    sec_ids = [s.get("id") for s in sections if isinstance(s, dict)]
    for sid, n in Counter(sec_ids).items():
        if n > 1:
            err.append(f"sections: duplicate id {sid!r}")
    for k, s in enumerate(sections):
        if not isinstance(s, dict) or not text(s.get("id")) or not text(s.get("title")):
            err.append(f"sections[{k}]: needs id and title")

    qs = data.get("questions")
    if not isinstance(qs, list) or not qs:
        err.append("questions: required, at least one")
        return err, warn

    seen_id, seen_stem = set(), {}
    longest_correct = 0
    uses_latex = False
    per_sec = Counter()
    for k, q in enumerate(qs):
        tag = f"questions[{k}]"
        if not isinstance(q, dict):
            err.append(f"{tag}: must be an object")
            continue
        qid = q.get("id")
        tag = f"{tag} ({qid})" if qid else tag
        if not text(qid):
            err.append(f"{tag}: id required")
        elif qid in seen_id:
            err.append(f"{tag}: duplicate id")
        seen_id.add(qid)

        if not text(q.get("stem")):
            err.append(f"{tag}: stem required")
        else:
            key = re.sub(r"\s+", " ", q["stem"]).strip().lower()
            if key in seen_stem:
                err.append(f"{tag}: same stem as {seen_stem[key]}")
            seen_stem[key] = qid

        if sections:
            if q.get("section") not in sec_ids:
                err.append(f"{tag}: section {q.get('section')!r} is not in sections")
            per_sec[q.get("section")] += 1

        opts = q.get("options")
        if not isinstance(opts, list) or not 2 <= len(opts) <= 6 or not all(text(o) for o in opts):
            err.append(f"{tag}: options must be 2 to 6 non-empty strings")
            continue
        if len({o.strip().lower() for o in opts}) != len(opts):
            err.append(f"{tag}: two options are identical")
        ans = q.get("answer")
        if not isinstance(ans, int) or isinstance(ans, bool) or not 0 <= ans < len(opts):
            err.append(f"{tag}: answer must be the 0-based index of the correct option")
            continue

        shuffles = data.get("shuffleOptions", True) and q.get("shuffle", True)
        if shuffles and any(POSITIONAL.search(o) for o in opts):
            err.append(f'{tag}: an option refers to other options by position; set "shuffle": false')
        if not text(q.get("explain")):
            warn.append(f"{tag}: no explain line (shown after answering and used by the AI explanation)")
        if len(opts[ans]) == max(len(o) for o in opts) and len(opts[ans]) > 1.4 * sorted(len(o) for o in opts)[-2]:
            longest_correct += 1
        if any(LATEX.search(s) for s in [q.get("stem", ""), q.get("explain", "") or "", *opts]):
            uses_latex = True
        if q.get("image") and not str(q["image"]).startswith("data:") and not (base / q["image"]).is_file():
            err.append(f"{tag}: image file not found: {q['image']}")

    for s in sections:
        if isinstance(s, dict) and per_sec.get(s.get("id"), 0) == 0:
            err.append(f"section {s.get('id')!r}: no questions")
        elif isinstance(s, dict) and per_sec[s.get("id")] < 3:
            warn.append(f"section {s.get('id')!r}: only {per_sec[s.get('id')]} question(s)")
    if longest_correct > 0.4 * len(qs):
        warn.append(f"{longest_correct}/{len(qs)} questions have a correct option much longer than the rest (a give-away)")
    if uses_latex and not data.get("math"):
        warn.append('LaTeX found but "math" is not true: formulas will show as raw text')
    return err, warn


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read {path}: {e}")
    err, warn = validate(data, path.parent)
    for w in warn:
        print("warning:", w)
    for e in err:
        print("ERROR:", e)
    n = len(data.get("questions") or []) if isinstance(data, dict) else 0
    print(f"{path.name}: {n} questions, {len(err)} error(s), {len(warn)} warning(s)")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()

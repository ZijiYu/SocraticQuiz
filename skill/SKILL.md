---
name: socratic-quiz
description: Turn study notes for any subject into a multiple-choice practice web page (per-section drills, wrong-answer book, AI explanations) by writing only a quiz.json and building it with the SocraticQuiz engine; also writes missed questions back into the notes. Use when the user asks for MCQs, a quiz page or practice questions from notes, slides or a textbook chapter.
---

# SocraticQuiz

The page engine is fixed. Per quiz you write ONE file, `quiz.json`. Never write or edit HTML, never print the template, never paste the bank back into chat.

## 1. Get the engine

Need three files, layout kept: `template/index.html`, `scripts/build.py`, `scripts/validate.py`.

1. Already in the working directory as `SocraticQuiz/` → use it.
2. Otherwise `git clone --depth 1 https://github.com/ZijiYu/SocraticQuiz.git`.
3. If the clone fails and device tools are present → stage those three files from the user's local `SocraticQuiz` folder (ask once where it is).
4. Otherwise ask the user for the repo.

Do not read `template/index.html`; it is only an input to the build.

## 2. Read the notes and settle the plan

Read the notes (large files: one chapter at a time). Decide without asking unless unclear:

- **Sections**: the notes' top-level chapters, in order.
- **Count**: 8–15 per section; cover every "exam tip / common trap" the notes flag.
- **Stem language**: the language the exam is in. **Explanation language** and `uiLang`: the user's language.
- `math: true` only if the notes contain formulas.

## 3. Write quiz.json

```json
{ "id": "course-topic", "title": "…", "description": "…", "source": "textbook / notes, chapters",
  "uiLang": "zh", "explainLang": "简体中文", "math": false,
  "sections": [{ "id": "ch1", "title": "…", "subtitle": "…" }],
  "questions": [{ "id": "ch1-01", "section": "ch1", "stem": "…", "options": ["…","…","…","…"],
                  "answer": 0, "explain": "one line from the notes" }] }
```

- `answer` is the 0-based index. Put the correct option anywhere; the page shuffles options.
- Text supports `` `code` ``, fenced code blocks, and `$LaTeX$` when `math` is true. In JSON every backslash is doubled.
- Optional per question: `"shuffle": false` (required when an option says "all of the above", "both A and C"…), `"image": "relative/path.png"`, `"imageAlt"`.
- Keep `id`s stable when you revise a bank: the learner's wrong-answer book is keyed by them.

Question rules:

- Every answer must be checkable against a specific line of the notes; put that line in `explain`. If the notes are ambiguous or mark something as unverified, skip it.
- One defensible answer. Distractors are real neighbouring concepts from the same notes, same length and grammar as the answer.
- Prefer applying a concept to a scenario over recalling a definition. Mix in NOT/EXCEPT items where the notes list traps; capitalise NOT/EXCEPT.
- No "all/none of the above" unless the source exam uses them.

## 4. Build and publish

```
python3 SocraticQuiz/scripts/build.py path/to/quiz.json
```

Fix every ERROR and rebuild; read warnings and fix the ones that are real. Output: `SocraticQuiz/dist/<id>/index.html`, one self-contained file.

- Artifact tools available: publish that file with title = quiz title, then declare capabilities `{"sample":{},"db":{},"user":{}}` (new page: publish first, then declare). These light up the AI explanation button and the results record.
- No artifact tools: send the HTML file. It works offline except formulas and AI.
- Revising a quiz: edit `quiz.json`, rebuild, republish to the same artifact.

Tell the user the question count per section and anything in the notes you skipped as unverifiable.

## 5. Write missed questions back to the notes (when asked)

Read document `results/latest` from the artifact's database: `wrong[]` has `id`, `section`, `stem`, `pickedText`, `correctText`, `explain`, `times`. If it is empty, ask the user to open the page once so it syncs.

Append one section to the END of the notes file, changing nothing else: an overview table (question, topic, picked, correct), then per question the stem with options, why the picked option is wrong, the concept, and a one-line rule for telling them apart; finish with patterns shared across the misses. Re-stage the notes file right before writing so the user's latest edits are kept.

---
name: pdf-study-guide
description: Use when asked to make a study guide, review sheet, exam prep packet, revision notes, or cheat sheet as a PDF (or printable document) for a test, exam, quiz, or course unit.
---

# PDF Study Guides

## Overview

A study guide is a **self-testing tool, not a summary to reread**. Practice testing and spaced
practice are the only two techniques Dunlosky et al. (2013) rate as high utility; rereading,
highlighting and summarizing are rated low. So the questions and the review schedule are the
product, and the explanations exist to support them.

You write the content as a JSON spec. `scripts/build_guide.py` handles the layout: fonts with a
glyph check, callouts, answer lines, bookmarks, a TOC, an answer key gathered from every question,
and a two-column summary page. Don't hand-build reportlab layout.

## Workflow

1. **Pin down the inputs:** subject and level, exam date (or days left), scope, and any notes or
   syllabus the user gave you. Ground facts in the provided material. If you add something beyond
   it, keep it standard textbook content. When the exam's scope is unknown, say so on the cover.
2. **Plan the content** with the recipe below.
3. **Write `spec.json`.** The format is in `spec-format.md` and a full working example is in
   `example-spec.json`. Copy the example and change it.
4. **Build and look:**
   `python <skill-dir>/scripts/build_guide.py spec.json out.pdf --preview out_png`
   (on Windows, set `PYTHONIOENCODING=utf-8`). Fix every `WARNING`, then open the preview PNGs and
   check for cramped flows, a stray near-empty page, and anything that is unreadable.
5. **Deliver** the PDF path, a one-line summary of what's inside, and the study schedule.

## Content recipe

| Part | What it contains |
|---|---|
| Cover `intro` | A topic table: topic · weight · priority (must/should/nice). If official weights are unknown, title the column "Importance (estimate)". |
| `schedule` | See **Schedule** below |
| `pretest` | 3–6 short questions across the whole scope, tried **before** studying |
| Each section | Short explanation in chunks → 1–3 callouts (definition / formula / common mistake) → a `flow` diagram or image if there's a process → `worked` example then `faded` example for any procedure → **at least 3 questions** |
| Section questions | Mostly `short`/`long` free recall; include at least 1 **why/how** question (e.g. "Why does X cause Y?", "How does A differ from B?"). Shape the rest to the exam format (table below). |
| `recall` table | Terms, structures and facts that students should cover-and-test |
| `mixed_review` | Questions that mix all sections and question types, so the student must choose which idea applies; draw on earlier sections |
| Answers | Every question has an `answer` and an `explain` (the why; for MC, why the trap answer is wrong) |
| `cheat_sheet` | One page: formulas, key tables, top traps. It is for final review, not for learning. |

**Match the exam format.** Practice what the exam asks for:

| Exam has | Put in the guide |
|---|---|
| Problems / calculations | `worked` → `faded` per procedure, `long` show-your-work questions, `formula` callouts |
| Multiple choice | A few `mc` per section with trap-explaining `explain`. Never the majority. With no MC on the exam, use no `mc` at all. |
| Term IDs / definitions | A `recall` table of likely terms (this is the most valuable block for ID exams); a `template` callout for the ID answer shape (what / when / significance); `worked` + `faded` IDs |
| Essays | A `template` callout for essay structure; `long` "build a thesis + 3 pieces of evidence" questions per section; one `essay` question (a full timed essay) in the mixed review |
| Dated events (history, literature) | A `timeline` block, not `flow` |
| Processes / cycles (science) | `flow` (4 boxes or fewer) or an `image` |

Put the exam format (question types, length, what's allowed) in a cover callout. Every `callout`
accepts `label`, so use subject-appropriate titles rather than "Key formula" in a humanities guide.

**Schedule:** compute the real exam date and weekday from today's date and print it in the
subtitle. If "in N days" lands on a weekend, keep the date but flag it on the cover ("check your
exam date"). Lay out the sessions from today until the day before the exam, in this order:
1. **Learning sessions:** one per section (combine sections when there are fewer days than sections).
   Each session = re-test the previous session's misses, then study the section and answer its questions.
2. **Gap:** one day off, if the calendar allows it. Spacing beats cramming.
3. **Mixed review:** closed book, re-test every miss so far.
4. **Exam day:** summary page only, 10 minutes.

With 1–2 days: pretest + the most important sections on day 1, the rest of the sections + mixed review on day 2.

**Sizing:** about 1–2 pages per section and 4–6 questions per section. Total length should match the
time: roughly 6–8 pages of sections per study day. If it's over that, merge sections (`"new_page": false`)
and cut explanation and `nice` material before you cut questions.

**Exam scope:** for standardized-exam courses (AP, IB, A-level, board exams), follow the official
course description: test processes, reasoning and predictions from data rather than trivia, and mark
the items it excludes as optional. When the test date isn't the official exam's (e.g. "AP Bio exam"
in December), it is a class unit test. Use the course description as a guide, and put a cover
note that the teacher's exact scope is unknown.

## Layout rules (the builder can't fix these for you)

- **Flow diagrams:** at most 4 boxes, about 3 short words each, with no word longer than about 10
  characters. The builder shrinks the font and warns when a word still doesn't fit; that means
  shorten the words.
- **Sub/superscripts:** use `<sub>`/`<super>` markup (more consistent than Unicode ₂ ⁺). If two
  stack up on adjacent wrapped lines in a narrow callout or box, reword the text.
- **Section titles:** keep them to one line.
- **Faded examples** are numbered like questions (e.g. 2.1) and their hidden steps appear in the key.
  Put them before the section's other questions.
- **Warnings:** treat every builder `WARNING` as a bug. "page N is nearly empty" means content
  spilled over a page boundary: trim the explanations or questions just before it, or set
  `"lines"` lower on long questions.

## Common mistakes

| Mistake | Fix |
|---|---|
| Pages of explanation with a quiz only at the end | Questions inside every section; the builder warns under 3 |
| Mostly multiple-choice practice | Free recall and short answer; the builder warns when MC is the majority |
| Answers printed next to questions | Put answers only in `answer`; they go to the key automatically |
| No date-based plan | `schedule` counting back from the exam date |
| Every topic looks equally important | `priority` on each section plus the cover weight table |
| Decorative images or repeated text | Use a visual only if it explains a process or structure |
| Characters that render as boxes (✓ ⇒ ✗ with Arial) | The build stops and names them; replace them or set `fonts` |
| Delivering without looking at it | Always run `--preview` and look at the PNGs |

## When the request is different

- **"Cheat sheet only" / one page:** give only `title` and `cheat_sheet` (no `sections`). The output
  is a two-column reference page. Tell the user it is for final review, and offer the full guide
  for actual studying.
- **Not a PDF** (Word, Google Docs, slides): apply the same content recipe, using that format's tools.

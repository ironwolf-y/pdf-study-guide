# pdf-study-guide

A Claude Code skill that makes printable PDF study guides built on learning science: a pretest, a dated review schedule, questions in every section (mostly free recall), worked and faded examples, a mixed review, an answer key with explanations, and a one-page summary.

## Install

```
git clone https://github.com/ironwolf-y/pdf-study-guide ~/.claude/skills/pdf-study-guide
pip install reportlab pymupdf   # pymupdf is optional, used for page previews
```

Then ask Claude for a study guide ("make me a PDF study guide for my chem quiz on Friday").

## Use the builder directly

```
python scripts/build_guide.py example-spec.json out.pdf --preview out_png
```

See `spec-format.md` for the JSON format and `SKILL.md` for the content recipe.

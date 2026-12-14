# Study guide spec format (JSON)

`python scripts/build_guide.py spec.json out.pdf --preview png_dir`

The working example is `example-spec.json`. Every text string accepts reportlab mini-markup:
`<b> <i> <u> <sub> <super> <br/> <font size="9" color="#555">`. A bare `&` or `<` (like `a < b`) is
escaped for you. Unicode such as `Δ → ≤ ½ ²` works; the script stops with an error naming any character
the font lacks.

## Top level

| Key | Required | Meaning |
|---|---|---|
| `title` | yes | Cover title and PDF metadata title |
| `subtitle` | | Course · unit · exam date |
| `header` | | Running header on pages 2+ (defaults to title) |
| `intro` | | Blocks on the cover, such as a topic/weight/priority table |
| `schedule` | | `[{"when": "Mon Oct 13", "tasks": "..."}]` with a "Done" tick column |
| `pretest` | | `{"note"?: str, "items": [question...]}` numbered P.1, P.2 … |
| `sections` | yes | `[{"title", "priority"?: "must"/"should"/"nice", "new_page"?: true, "blocks": [...]}]` |
| `mixed_review` | | `{"note"?, "items": [question...]}` numbered M.1 … |
| `cheat_sheet` | | `{"title"?, "font_size"?: 8.5, "blocks": [...]}` set as the last page, in two columns |
| `paper` | | `"letter"` (default) or `"a4"` |
| `font_size` | | Body text size in pt, default 10.5 |
| `fonts` | | `[regular, bold, italic, bolditalic]` TTF paths. By default it tries DejaVu Sans, then Arial |

The cover always gets a "How to use this guide" box and a table of contents. The Answer key is
generated from every question's `answer` / `explain`, grouped by section, and placed after the mixed review.

## Blocks (inside `sections[].blocks`, `intro`, `cheat_sheet.blocks`)

| Block | Shape |
|---|---|
| paragraph | a bare string, or `{"type":"p","text":...}` |
| subheading | `{"type":"heading","text":...}` (adds a bookmark) |
| bullets | `{"type":"bullets","items":[...]}` |
| callout | `{"type":"callout","kind":"definition\|formula\|key\|template\|mistake\|tip\|why\|example","text":...,"label"?:...}` (`label` overrides the printed title, e.g. "Essay structure") |
| table | `{"type":"table","header":[...],"rows":[[...]],"widths"?:[relative numbers]}` |
| recall (cover-and-test) | `{"type":"recall","rows":[[prompt, answer],...],"left"?,"right"?}` |
| process diagram | `{"type":"flow","steps":[...],"labels"?:[arrow labels],"caption"?}` (at most 4 boxes, ~3 short words each) |
| timeline | `{"type":"timeline","events":[["June 28 1914","Franz Ferdinand assassinated"],...],"date_frac"?:0.2,"caption"?}`: any length, for dated chronologies |
| image | `{"type":"image","path":"rel/to/spec.png","width_frac"?:0.8,"caption"?}` |
| worked example | `{"type":"worked","problem":...,"steps":[...],"explain_prompt"?:...}` |
| faded example | `{"type":"faded","problem":...,"steps":[...],"hide_last":N}`: numbered like a question, with the hidden steps given in the key |
| questions | `{"type":"questions","items":[question...]}` |
| page break | `{"type":"pagebreak"}` |

## Question

```json
{"type": "short|long|essay|mc|cloze", "q": "...", "answer": "...", "explain": "...",
 "choices": ["..."], "lines": 3}
```
- `type` defaults to `short` (2 answer lines). `long` gets 6 lines, `essay` 22 (a timed-essay page), `mc` and `cloze` get none; `lines` overrides this.
- `answer` is required. `explain` gives the *why*, and for MC it says why the tempting wrong option is wrong.
- `mc`: `answer` is the letter (`"B"`).
- `cloze`: put `____` in `q` (widened automatically to a writable blank).
- `faded` blocks share the section's question numbering.

## Builder warnings (fix them before delivering)
`no pretest`, `no review schedule`, `no mixed review`, `section N has k questions (want >= 3)`,
`section N is mostly multiple choice`, `question X has no 'explain'`,
`flow ...: a word is too wide for its box`, `page N is nearly empty (overflow?)`.

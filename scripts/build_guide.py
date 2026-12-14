#!/usr/bin/env python3
"""Build a print-ready PDF study guide from a JSON spec.

Usage:  python build_guide.py spec.json out.pdf [--preview DIR]

The spec format is documented in ../spec-format.md. Requires reportlab.
--preview renders every page to PNG (needs pymupdf or pypdfium2) so you can look at it.
Exit codes: 0 ok, 2 glyph missing from font, 3 bad spec.
"""
import argparse, html, json, os, re, sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

# ---------------------------------------------------------------- fonts
FONT_SETS = [  # regular, bold, italic, bold-italic. First set that exists wins.
    ["C:/Windows/Fonts/DejaVuSans.ttf", "C:/Windows/Fonts/DejaVuSans-Bold.ttf",
     "C:/Windows/Fonts/DejaVuSans-Oblique.ttf", "C:/Windows/Fonts/DejaVuSans-BoldOblique.ttf"],
    ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"],
    ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf",
     "C:/Windows/Fonts/ariali.ttf", "C:/Windows/Fonts/arialbi.ttf"],
    ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
     "/System/Library/Fonts/Supplemental/Arial Italic.ttf", "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"],
]


def register_fonts(override):
    sets = [override] if override else FONT_SETS
    for s in sets:
        if all(os.path.exists(p) for p in s):
            for name, path in zip(("Body", "Body-B", "Body-I", "Body-BI"), s):
                pdfmetrics.registerFont(TTFont(name, path))
            pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-B",
                                          italic="Body-I", boldItalic="Body-BI")
            return s[0]
    sys.exit("No usable TrueType font found. Set \"fonts\": [regular, bold, italic, bolditalic] in the spec.")


def all_text(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, list):
        for x in node:
            yield from all_text(x)
    elif isinstance(node, dict):
        for k, v in node.items():
            if k not in ("path", "type", "fonts", "paper", "priority"):
                yield from all_text(v)


def check_glyphs(spec, font_path):
    cmap = pdfmetrics.getFont("Body").face.charToGlyph
    missing = {}
    for s in all_text(spec):
        plain = html.unescape(re.sub(r"<[^>]+>", "", s))
        for ch in plain:
            if ord(ch) >= 32 and ord(ch) not in cmap:
                missing.setdefault(ch, plain[:60])
    if missing:
        print(f"ERROR: font {os.path.basename(font_path)} has no glyph for:", file=sys.stderr)
        for ch, ctx in missing.items():
            print(f"  {ch!r} U+{ord(ch):04X}  in: {ctx}", file=sys.stderr)
        print("Replace those characters (e.g. ✓→'yes', ⇒→'→' or '=>') or point \"fonts\" at a font that has them.",
              file=sys.stderr)
        sys.exit(2)


# ---------------------------------------------------------------- markup safety
ALLOWED = r"/?(b|i|u|sub|super|sup|br|font|strike|a|span|greek)\b"


def fix(s):
    """Escape bare & and < that are not reportlab markup, so authors can write 'a < b & c'."""
    s = re.sub(r"&(?!#?\w+;)", "&amp;", str(s))
    return re.sub(r"<(?!" + ALLOWED + ")", "&lt;", s)


# ---------------------------------------------------------------- styles
INK, GREY, RULE = colors.HexColor("#1a1a1a"), colors.HexColor("#555555"), colors.HexColor("#bbbbbb")
CALLOUTS = {  # kind: (label, tint, bar)  -- tints are light so they survive grayscale printing
    "definition": ("Definition", "#eef2f7", "#2b4c7e"),
    "formula": ("Key formula", "#f2f2f2", "#000000"),
    "mistake": ("Common mistake", "#fbeee6", "#a0471b"),
    "tip": ("Exam tip", "#eef6ee", "#2e6b34"),
    "why": ("Why it matters", "#f5f0fa", "#5b3a8a"),
    "example": ("Example", "#fff8e6", "#8a6d1b"),
    "key": ("Key idea", "#f2f2f2", "#000000"),
    "template": ("Template", "#eef2f7", "#2b4c7e"),
}
PRIORITY = {"must": "MUST KNOW", "should": "SHOULD KNOW", "nice": "NICE TO KNOW"}


def make_styles(size):
    lead = round(size * 1.45, 1)
    body = ParagraphStyle("body", fontName="Body", fontSize=size, leading=lead, textColor=INK, spaceAfter=size * 0.55)
    return {
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=size - 1.5, leading=lead - 2, textColor=GREY),
        "cell": ParagraphStyle("cell", parent=body, fontSize=size - 1, leading=lead - 1, spaceAfter=0),
        "cellc": ParagraphStyle("cellc", parent=body, fontSize=size - 1, leading=lead - 1, spaceAfter=0, alignment=1),
        "bullet": ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=3, spaceAfter=size * 0.3),
        "choice": ParagraphStyle("choice", parent=body, leftIndent=22, spaceAfter=1),
        "q": ParagraphStyle("q", parent=body, spaceBefore=size * 0.5, spaceAfter=size * 0.3),
        "h1": ParagraphStyle("h1", parent=body, fontName="Body-B", fontSize=size + 7, leading=size + 11,
                             spaceBefore=4, spaceAfter=size * 0.7, keepWithNext=1),
        "h2": ParagraphStyle("h2", parent=body, fontName="Body-B", fontSize=size + 2.5, leading=size + 6,
                             spaceBefore=size, spaceAfter=size * 0.35, keepWithNext=1),
        "title": ParagraphStyle("title", parent=body, fontName="Body-B", fontSize=26, leading=31, spaceAfter=6),
        "subtitle": ParagraphStyle("subtitle", parent=body, fontSize=13, leading=17, textColor=GREY, spaceAfter=14),
    }


def tstyle(*extra):
    return TableStyle([("FONTNAME", (0, 0), (-1, -1), "Body"), ("VALIGN", (0, 0), (-1, -1), "TOP"), *extra])


WARNINGS = []  # filled while building


# ---------------------------------------------------------------- document
class Doc(BaseDocTemplate):
    def __init__(self, fn, spec, pagesize):
        m = 0.9 * inch
        super().__init__(fn, pagesize=pagesize, leftMargin=m, rightMargin=m, topMargin=0.85 * inch,
                         bottomMargin=0.8 * inch, title=spec["title"], author=spec.get("author", ""),
                         initialFontName="Body", lang=spec.get("lang", "en-US"))
        self.header = spec.get("header", spec["title"])
        one = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="one")
        gap = 0.25 * inch
        cw = (self.width - gap) / 2
        two = [Frame(self.leftMargin, self.bottomMargin, cw, self.height, id="L"),
               Frame(self.leftMargin + cw + gap, self.bottomMargin, cw, self.height, id="R")]
        tpl = [PageTemplate("one", [one], onPage=self.chrome), PageTemplate("two", two, onPage=self.chrome)]
        self.addPageTemplates(tpl[::-1] if not spec["sections"] else tpl)  # sheet-only: 2 columns from page 1
        self.col_width = cw

    def beforeDocument(self):
        self._hn = 0  # reset each multiBuild pass so bookmark keys are stable

    def chrome(self, c, doc):
        w, h = doc.pagesize
        c.saveState()
        c.setFont("Body", 8.5)
        c.setFillColor(GREY)
        if doc.page > 1:
            c.drawString(doc.leftMargin, h - 0.55 * inch, self.header)
        c.drawRightString(w - doc.rightMargin, 0.5 * inch, f"Page {doc.page}")
        c.restoreState()

    def afterFlowable(self, f):
        mark = getattr(f, "_mark", None)
        if mark:
            lvl, text = mark
            key = f"h{self._hn}"
            self._hn += 1
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=lvl, closed=False)
            self.notify("TOCEntry", (lvl, text, self.page, key))


def heading(text, style, level, label=None):
    p = Paragraph(fix(text), style)
    p._mark = (level, re.sub(r"<[^>]+>", "", html.unescape(text)))
    if not label:
        return p
    tag = ParagraphStyle("tag", parent=style, fontName="Body-B", fontSize=8, leading=10, spaceBefore=0,
                         spaceAfter=0, textColor=GREY)
    p.style = ParagraphStyle("h1t", parent=style, spaceBefore=0)
    return KeepTogether([Paragraph(label, tag), p])


# ---------------------------------------------------------------- builder
class Builder:
    def __init__(self, spec, doc):
        self.spec, self.doc = spec, doc
        self.base = os.path.dirname(os.path.abspath(spec["_path"]))
        self.answers = []  # (group title, [(label, answer html)])
        self.qcount = {}

    # ---- blocks
    def block(self, b, st, width, sec):
        if isinstance(b, str):
            return [Paragraph(fix(b), st["body"])]
        t = b.get("type")
        if t == "p":
            return [Paragraph(fix(b["text"]), st["body"])]
        if t == "heading":  # CondPageBreak: keepWithNext can't hold a heading to a following table
            return [CondPageBreak(1.6 * inch), heading(b["text"], st["h2"], 1)]
        if t == "timeline":
            rows = [[Paragraph(f"<b>{fix(d)}</b>", st["cell"]), Paragraph(fix(e), st["cell"])] for d, e in b["events"]]
            tb = Table(rows, colWidths=[width * b.get("date_frac", 0.2), width * (1 - b.get("date_frac", 0.2))])
            tb.setStyle(tstyle(("LINEAFTER", (0, 0), (0, -1), 2, INK), ("LINEBELOW", (0, 0), (-1, -2), 0.25, RULE),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)))
            out = [CondPageBreak(1.2 * inch), tb]
            if b.get("caption"):
                out.append(Paragraph(f"<i>{fix(b['caption'])}</i>", st["small"]))
            return out + [Spacer(1, 10)]
        if t == "bullets":
            return [Paragraph(fix(x), st["bullet"], bulletText="•") for x in b["items"]] + [Spacer(1, 3)]
        if t == "callout":
            label, tint, bar = CALLOUTS[b.get("kind", "tip")]
            label = b.get("label", label)
            tb = Table([[Paragraph(f'<font size="{st["cell"].fontSize - 1}"><b>{fix(label.upper())}</b></font><br/>'
                                   + fix(b["text"]), st["cell"])]], colWidths=[width - 4])
            tb.setStyle(tstyle(("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(tint)),
                               ("LINEBEFORE", (0, 0), (0, -1), 4, colors.HexColor(bar)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)))
            return [KeepTogether([tb, Spacer(1, 8)])]
        if t == "table":
            return [self.table(b, st, width)]
        if t == "recall":
            hdr = [b.get("left", "Prompt"), b.get("right", "Answer — cover this column")]
            rows = [[Paragraph(f"<b>{fix(h)}</b>", st["cell"]) for h in hdr]]
            rows += [[Paragraph(fix(a), st["cell"]), Paragraph(fix(c), st["cell"])] for a, c in b["rows"]]
            tb = Table(rows, colWidths=[width * 0.42, width * 0.58], repeatRows=1)
            tb.setStyle(tstyle(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9d9d9")),
                               ("LINEAFTER", (0, 0), (0, -1), 2, INK),
                               ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
                               ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)))
            return [CondPageBreak(1.2 * inch), tb, Spacer(1, 10)]
        if t == "flow":
            return [self.flow(b, st, width)]
        if t == "image":
            path = os.path.join(self.base, b["path"])
            img = Image(path)
            w = width * b.get("width_frac", 0.8)
            img.drawHeight, img.drawWidth = img.imageHeight * w / img.imageWidth, w
            out = [img]
            if b.get("caption"):
                out.append(Paragraph(f"<i>{fix(b['caption'])}</i>", st["small"]))
            return [KeepTogether(out + [Spacer(1, 8)])]
        if t == "worked":
            rows = [Paragraph(f"<b>Worked example.</b> {fix(b['problem'])}", st["body"])]
            rows += [Paragraph(fix(s), st["bullet"], bulletText=f"{i}.") for i, s in enumerate(b["steps"], 1)]
            if b.get("explain_prompt"):
                rows.append(Paragraph(f"<i>Self-explain:</i> {fix(b['explain_prompt'])}", st["small"]))
            return [KeepTogether(rows + [Spacer(1, 6)])]
        if t == "questions":
            return [f for q in b["items"] for f in self.question(q, st, width, sec)]
        if t == "faded":
            return self.question({**b, "type": "faded", "q": b["problem"]}, st, width, sec)
        if t == "pagebreak":
            return [PageBreak()]
        sys.exit(f"Unknown block type: {t!r}")

    def table(self, b, st, width):
        fr = b.get("widths") or [1 / len(b["header"])] * len(b["header"])
        rows = [[Paragraph(f"<b>{fix(h)}</b>", st["cell"]) for h in b["header"]]]
        rows += [[Paragraph(fix(c), st["cell"]) for c in r] for r in b["rows"]]
        tb = Table(rows, colWidths=[width * f / sum(fr) for f in fr], repeatRows=1)
        tb.setStyle(tstyle(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9d9d9")),
                           ("LINEBELOW", (0, 0), (-1, 0), 1, INK),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
                           ("GRID", (0, 0), (-1, -1), 0.25, RULE)))
        return KeepTogether([tb, Spacer(1, 10)]) if len(rows) <= 12 else tb

    def flow(self, b, st, width):
        steps, labels = b["steps"], b.get("labels", [])
        aw = min(0.5 * inch, width * 0.08)
        bw = (width - aw * (len(steps) - 1)) / len(steps)
        words = [w for s in steps for w in re.sub(r"<[^>]+>", "", html.unescape(s)).split()]
        size = st["cellc"].fontSize
        while size > 7 and max(pdfmetrics.stringWidth(w, "Body-B", size) for w in words) > bw - 10:
            size -= 0.5
        if max(pdfmetrics.stringWidth(w, "Body-B", size) for w in words) > bw - 10:
            WARNINGS.append(f"flow {steps[:2]}...: a word is too wide for its box; use fewer boxes or shorter words")
        box = ParagraphStyle("box", parent=st["cellc"], fontSize=size, leading=size * 1.3)
        cells, widths = [], []
        for i, s in enumerate(steps):
            cells.append(Paragraph(f"<b>{fix(s)}</b>", box))
            widths.append(bw)
            if i < len(steps) - 1:
                lab = fix(labels[i]) if i < len(labels) else ""
                cells.append(Paragraph(f'<font size="7.5">{lab}</font><br/>→', st["cellc"]))
                widths.append(aw)
        tb = Table([cells], colWidths=widths)
        sty = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 6),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
        for c in range(0, len(cells), 2):
            sty += [("BOX", (c, 0), (c, 0), 0.8, INK), ("BACKGROUND", (c, 0), (c, 0), colors.HexColor("#f2f2f2"))]
        tb.setStyle(tstyle(*sty))
        out = [tb]
        if b.get("caption"):
            out.append(Paragraph(f"<i>{fix(b['caption'])}</i>", st["small"]))
        return KeepTogether(out + [Spacer(1, 10)])

    def lines(self, n, width):
        tb = Table([[""]] * n, colWidths=[width - 22], rowHeights=[21] * n)
        tb.setStyle(tstyle(("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999"))))
        tb.hAlign = "RIGHT"
        return tb

    def question(self, q, st, width, sec):
        prefix, group = sec
        n = self.qcount[prefix] = self.qcount.get(prefix, 0) + 1
        label = f"{prefix}.{n}"
        kind = q.get("type", "short")
        if "answer" not in q and kind != "faded":
            sys.exit(f"Question {label} has no 'answer' (every question needs one for the key).")
        qtext = re.sub(r"_{3,}", "_" * 16, fix(q["q"]))
        parts = [Paragraph(f"<b>{label}</b>&nbsp;&nbsp;{qtext}", st["q"])]
        if kind == "mc":
            parts += [Paragraph(f"<b>{chr(65 + i)}</b>&nbsp;&nbsp;{fix(c)}", st["choice"])
                      for i, c in enumerate(q["choices"])]
        if kind == "faded":
            shown = len(q["steps"]) - q.get("hide_last", 1)
            parts += [Paragraph(fix(s), st["bullet"], bulletText=f"{i}.") for i, s in enumerate(q["steps"][:shown], 1)]
            for i in range(shown + 1, len(q["steps"]) + 1):
                parts += [Paragraph(f"{i}. <i>your step</i>", st["small"]), self.lines(2, width)]
            ans = "<br/>".join(f"Step {i}: {fix(s)}" for i, s in enumerate(q["steps"], 1)
                               if i > shown)
        else:
            ans = f"<b>{fix(q['answer'])}</b>"
        default_lines = {"short": 2, "long": 6, "essay": 22, "mc": 0, "cloze": 0, "faded": 0}[kind]
        nl = q.get("lines", default_lines)
        if nl:
            parts.append(self.lines(nl, width))
        if str(q.get("explain", "")).strip():
            ans += f" — {fix(q['explain'])}"
        elif kind != "faded":
            WARNINGS.append(f"question {label} has no 'explain' (the key should say why)")
        if not self.answers or self.answers[-1][0] != group:
            self.answers.append((group, []))
        self.answers[-1][1].append((label, ans))
        if kind == "essay":  # too tall to keep together; keep the prompt with the first lines
            return [CondPageBreak(2.5 * inch)] + parts + [Spacer(1, 4)]
        return [KeepTogether(parts + [Spacer(1, 4)])]

    # ---- top level
    def build(self):
        s, st, W = self.spec, make_styles(self.spec.get("font_size", 10.5)), self.doc.width
        if not s["sections"]:  # one-page reference sheet only
            cs = s["cheat_sheet"]
            cst = make_styles(cs.get("font_size", 8.5))
            story = [heading(s["title"], cst["h1"], 0)]
            for b in cs["blocks"]:
                story += self.block(b, cst, self.doc.col_width, ("C", "Summary"))
            return story
        story = [Spacer(1, 0.4 * inch), Paragraph(fix(s["title"]), st["title"])]
        if s.get("subtitle"):
            story.append(Paragraph(fix(s["subtitle"]), st["subtitle"]))
        for b in s.get("intro", []):
            story += self.block(b, st, W, ("I", "Intro"))
        story += self.block({"type": "callout", "kind": "tip", "label": "How to use this guide", "text":
                             "Close the page and answer every numbered question <b>from memory</b> before checking "
                             "the Answer Key at the back. Mark the ones you miss and re-test them at your next "
                             "review session. Reading alone feels productive but is the least effective way to study."},
                            st, W, None)
        if s.get("schedule"):
            story.append(heading("Review schedule", st["h2"], 0))
            rows = [[Paragraph(f"<b>{h}</b>", st["cell"]) for h in ("When", "What to do", "Done")]]
            rows += [[Paragraph(fix(r["when"]), st["cell"]), Paragraph(fix(r["tasks"]), st["cell"]), ""]
                     for r in s["schedule"]]
            tb = Table(rows, colWidths=[W * 0.2, W * 0.68, W * 0.12], repeatRows=1)
            tb.setStyle(tstyle(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9d9d9")),
                               ("GRID", (0, 0), (-1, -1), 0.4, RULE)))
            story += [tb, Spacer(1, 12)]
        toc = TableOfContents()
        toc.tableStyle = tstyle(("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0))
        toc.levelStyles = [ParagraphStyle("t0", parent=st["body"], fontName="Body-B", spaceAfter=1),
                           ParagraphStyle("t1", parent=st["body"], leftIndent=16, fontSize=st["body"].fontSize - 1,
                                          spaceAfter=0)]
        story += [CondPageBreak(2.5 * inch), Paragraph("<b>Contents</b>", st["h2"]), toc]

        if s.get("pretest"):
            pt = s["pretest"]
            story += [PageBreak(), heading("Pretest", st["h1"], 0)]
            story.append(Paragraph(fix(pt.get("note", "Try these <b>before</b> studying. Guessing wrong is fine: "
                                                      "attempting first makes the later material stick.")), st["small"]))
            story += self.block({"type": "questions", "items": pt["items"]}, st, W, ("P", "Pretest"))

        for i, sec in enumerate(s["sections"], 1):
            story += [PageBreak() if sec.get("new_page", True) else CondPageBreak(2 * inch),
                      heading(f"{i}  {sec['title']}", st["h1"], 0, PRIORITY.get(sec.get("priority")))]
            for b in sec["blocks"]:
                story += self.block(b, st, W, (str(i), f"{i}  {sec['title']}"))

        if s.get("mixed_review"):
            mr = s["mixed_review"]
            story += [PageBreak(), heading("Mixed review", st["h1"], 0),
                      Paragraph(fix(mr.get("note", "Questions from all sections, shuffled. Decide which idea "
                                                   "each one needs before you answer.")), st["small"])]
            story += self.block({"type": "questions", "items": mr["items"]}, st, W, ("M", "Mixed review"))

        story += [PageBreak(), heading("Answer key", st["h1"], 0)]
        for group, items in self.answers:
            story.append(Paragraph(f"<b>{fix(group)}</b>", st["h2"]))
            story += [Paragraph(f"<b>{lab}</b>&nbsp;&nbsp;{ans}", st["body"]) for lab, ans in items]

        if s.get("cheat_sheet"):
            cs = s["cheat_sheet"]
            cst, cw = make_styles(cs.get("font_size", 8.5)), self.doc.col_width
            story += [NextPageTemplate("two"), PageBreak(), heading(cs.get("title", "One-page summary"), cst["h1"], 0)]
            for b in cs["blocks"]:
                story += self.block(b, cst, cw, ("C", "Summary"))
        return story


def lint(spec):
    warns = []
    if not spec["sections"]:
        return ["reference sheet only: no self-testing. Tell the user it is not a study method on its own."]
    if not spec.get("pretest"):
        warns.append("no pretest")
    if not spec.get("schedule"):
        warns.append("no review schedule")
    if not spec.get("mixed_review"):
        warns.append("no mixed review (interleaved questions from all sections)")
    for i, sec in enumerate(spec["sections"], 1):
        qs = [q for b in sec["blocks"] if isinstance(b, dict) for q in
              (b["items"] if b.get("type") == "questions" else [b] if b.get("type") == "faded" else [])]
        if len(qs) < 3:
            warns.append(f"section {i} '{sec['title']}' has {len(qs)} questions (want >= 3)")
        elif sum(q.get("type", "short") == "mc" for q in qs) > len(qs) / 2:
            warns.append(f"section {i} is mostly multiple choice; prefer short-answer recall")
    return warns


def sparse_pages(pdf):
    """Warn about overflow pages: a continuation page (not opening with a big heading), not the last,
    whose content ends in the top 30%."""
    try:
        import pymupdf
    except ImportError:
        return []
    d, out = pymupdf.open(pdf), []
    for i, page in enumerate(d):
        spans = [sp for b in page.get_text("dict")["blocks"] for ln in b.get("lines", []) for sp in ln["spans"]
                 if 0.7 * 72 < sp["bbox"][1] < page.rect.height - 0.75 * 72 and sp["text"].strip()]
        if not spans or i == len(d) - 1:
            continue
        opens_section = max(sp["size"] for sp in spans[:3]) >= 15
        if not opens_section and max(sp["bbox"][3] for sp in spans) < page.rect.height * 0.3:
            out.append(f"page {i + 1} is nearly empty (overflow?): trim the content before it or add a pagebreak")
    return out


def preview(pdf, outdir):
    os.makedirs(outdir, exist_ok=True)
    try:
        import pymupdf
        d = pymupdf.open(pdf)
        for i, p in enumerate(d, 1):
            p.get_pixmap(dpi=90).save(os.path.join(outdir, f"page{i:02d}.png"))
        return len(d)
    except ImportError:
        pass
    try:
        import pypdfium2 as pdfium
        d = pdfium.PdfDocument(pdf)
        for i in range(len(d)):
            d[i].render(scale=90 / 72).to_pil().save(os.path.join(outdir, f"page{i + 1:02d}.png"))
        return len(d)
    except ImportError:
        print("preview skipped: pip install pymupdf (or pypdfium2)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--preview", metavar="DIR")
    a = ap.parse_args()
    try:
        with open(a.spec, encoding="utf-8") as f:
            spec = json.load(f)
        spec["_path"] = a.spec
        assert spec.get("title"), "spec needs 'title'"
        assert spec.get("sections") or spec.get("cheat_sheet"), "spec needs 'sections' (or only 'cheat_sheet')"
        spec.setdefault("sections", [])
    except (ValueError, AssertionError) as e:
        print(f"Bad spec: {e}", file=sys.stderr)
        sys.exit(3)
    font = register_fonts(spec.get("fonts"))
    check_glyphs(spec, font)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    doc =Doc(a.out, spec, A4 if spec.get("paper") == "a4" else LETTER)
    doc.multiBuild(Builder(spec, doc).build())
    print(f"Wrote {a.out}  ({doc.page} pages, font {os.path.basename(font)})")
    for w in lint(spec) + sorted(set(WARNINGS)) + sparse_pages(a.out):
        print(f"WARNING: {w}")
    if a.preview:
        n = preview(a.out, a.preview)
        if n:
            print(f"Preview PNGs in {a.preview} - look at them before delivering.")


if __name__ == "__main__":
    main()

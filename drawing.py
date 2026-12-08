"""The board for letters and words: big, in a clear font, the way a child
reads them.

A letter fills the screen. A word is written with a little room between its
sounds (``parts``: "sh", "i", "p"), and while the teacher sounds it out the
sounds light up one at a time; when the word is said whole, it is all lit.
A sentence is written in lines, and while it is read the word being said
lights up, like karaoke. A choice of words is written side by side, numbered, so the child can say
which one. Under it, small, the line being said – the question in amber.

Other boards are teacher-core's own.
"""
from html import escape

from ovos_teacher_core.board import ACCENT, AMBER, BACKGROUND, CARD, DIM, LINE, TEXT

W, H = 960, 600
FONT = 'font-family="Andika, DejaVu Sans, Arial, sans-serif"'


def _frame():
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">',
            f'<rect width="{W}" height="{H}" fill="{BACKGROUND}"/>',
            f'<rect x="16" y="16" width="{W - 32}" height="{H - 32}" rx="28" fill="{CARD}" '
            f'stroke="{LINE}" stroke-width="3"/>']


def _caption(board):
    line = (board.get("current") or "").strip()
    if not line:
        return ""
    size = 34 if len(line) <= 44 else max(22, int(34 * 44 / len(line)))
    colour = AMBER if board.get("asking") else DIM
    return (f'<text x="{W / 2}" y="{H - 56}" {FONT} font-size="{size}" fill="{colour}" '
            f'text-anchor="middle">{escape(line)}</text>')


def _word(d, step):
    """A word, its sounds spaced. ``together``: written whole until it is
    worked out; ``hidden``: a blank per sound until then (blending – the
    child hears it, the screen mustn't read it to them); ``mark``: the sound
    the question is about, lit once it is worked out."""
    parts, mark = d["parts"], d.get("mark")
    n, out = len(parts), []
    size = min(200, int((W - 120) / max(1, sum(len(p) for p in parts) * 0.62 + 0.35 * (n - 1))))
    y = 300 + size * 0.36
    if step < 0 and d.get("together"):
        return [f'<text x="{W / 2}" y="{y:.0f}" {FONT} font-size="{size}" font-weight="bold" fill="{TEXT}" '
                f'text-anchor="middle">{escape("".join(parts))}</text>']
    char, gap = size * 0.62, size * 0.35
    x = (W - (sum(len(p) for p in parts) * char + gap * (n - 1))) / 2
    whole = step >= n
    for i, part in enumerate(parts):
        width = len(part) * char
        if step < 0 and d.get("hidden"):
            out.append(f'<rect x="{x + 6:.0f}" y="{300 + size * 0.42:.0f}" width="{width - 12:.0f}" height="10" '
                       f'rx="5" fill="{DIM}"/>')
            x += width + gap
            continue
        if mark is not None and step >= 0:
            lit, colour = i == mark % n, (ACCENT if i == mark % n else DIM)
        else:
            lit = whole or 0 <= i <= step
            colour = TEXT if whole or step < 0 else (ACCENT if lit else DIM)
        weight = ' font-weight="bold"' if lit or step < 0 else ""
        out.append(f'<text x="{x + width / 2:.0f}" y="{y:.0f}" {FONT} font-size="{size}"{weight} fill="{colour}" '
                   f'text-anchor="middle">{escape(part)}</text>')
        if lit and not whole and mark is None:
            out.append(f'<rect x="{x:.0f}" y="{300 + size * 0.5:.0f}" width="{width:.0f}" height="8" rx="4" '
                       f'fill="{ACCENT}"/>')
        x += width + gap
    return out


def _syllables(parts, step):
    """A word whole; once it is clapped, its syllables apart with an arc
    under each – one arc, one clap."""
    word = "".join(parts)
    size = min(180, int((W - 120) / max(1, len(word) * 0.62 + 0.5 * (len(parts) - 1))))
    y = 290 + size * 0.36
    if step < 0:
        return [f'<text x="{W / 2}" y="{y:.0f}" {FONT} font-size="{size}" font-weight="bold" fill="{TEXT}" '
                f'text-anchor="middle">{escape(word)}</text>']
    char, gap, out = size * 0.62, size * 0.5, []
    x = (W - (len(word) * char + gap * (len(parts) - 1))) / 2
    for part in parts:
        width = len(part) * char
        out.append(f'<text x="{x + width / 2:.0f}" y="{y:.0f}" {FONT} font-size="{size}" font-weight="bold" '
                   f'fill="{TEXT}" text-anchor="middle">{escape(part)}</text>')
        top = y + size * 0.22
        out.append(f'<path d="M{x + 4:.0f} {top:.0f} Q{x + width / 2:.0f} {top + size * 0.45:.0f} '
                   f'{x + width - 4:.0f} {top:.0f}" fill="none" stroke="{ACCENT}" stroke-width="8" '
                   f'stroke-linecap="round"/>')
        x += width + gap
    return out


def draw(board: dict):
    """The board as SVG, or None when it isn't a letter or a word."""
    d = board.get("drawing") or {}
    if d.get("kind") == "letter":
        out = _frame()
        out.append(f'<text x="{W / 2}" y="370" {FONT} font-size="340" font-weight="bold" fill="{TEXT}" '
                   f'text-anchor="middle">{escape(d["text"])}</text>')
    elif d.get("kind") == "word":
        out = _frame() + _word(d, board.get("step", -1))
    elif d.get("kind") == "syllables":
        out = _frame() + _syllables(d["parts"], board.get("step", -1))
    elif d.get("kind") == "sentence":
        out = _frame()
        words, step = d["words"], board.get("step", -1)
        length = sum(len(w) + 1 for w in words)
        size = 64 if length <= 40 else 50 if length <= 110 else 36 if length <= 220 else 28
        char, space = size * 0.58, size * 0.42
        rows, row, width = [], [], 0
        for i, w in enumerate(words):                 # wrap the words onto lines
            ww = len(w) * char
            if row and width + space + ww > W - 100:
                rows.append(row)
                row, width = [], 0
            row.append((i, w, ww))
            width += ww + (space if len(row) > 1 else 0)
        rows.append(row)
        y = 300 - (len(rows) - 1) * size * 0.75 + size * 0.36
        whole = step >= len(words)
        for row in rows:              # one line of text, the word being read lit up
            spans = []
            for i, w, _ in row:
                now = i == step and not whole
                colour = ACCENT if now else (TEXT if whole or step < 0 or i < step else DIM)
                weight = ' font-weight="bold"' if now or whole or step < 0 else ""
                spans.append(f'<tspan fill="{colour}"{weight}>{escape(w)}</tspan>')
            out.append(f'<text x="{W / 2}" y="{y:.0f}" {FONT} font-size="{size}" text-anchor="middle" '
                       f'xml:space="preserve">{" ".join(spans)}</text>')
            y += size * 1.5
    elif d.get("kind") == "choices":
        out = _frame()
        words = d["words"]
        size = min(130, int((W - 120) / max(1, sum(len(w) for w in words) * 0.62 + 1.2 * (len(words) - 1))))
        slot = (W - 80) / len(words)
        for i, word in enumerate(words):
            x = 40 + slot * (i + 0.5)
            out.append(f'<circle cx="{x:.0f}" cy="150" r="34" fill="{LINE}"/>'
                       f'<text x="{x:.0f}" y="163" {FONT} font-size="36" font-weight="bold" fill="{ACCENT}" '
                       f'text-anchor="middle">{i + 1}</text>'
                       f'<text x="{x:.0f}" y="{300 + size * 0.36:.0f}" {FONT} font-size="{size}" font-weight="bold" '
                       f'fill="{TEXT}" text-anchor="middle">{escape(word)}</text>')
    else:
        return None
    out.append(_caption(board))
    out.append("</svg>")
    return "".join(out)

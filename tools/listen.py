"""Hear how a voice says a language's sounds – to choose how they are written.

    python tools/listen.py da-DK path/to/da_DK-talesyntese-medium.onnx out/

Each sound in locale/<lang>/reading.yaml is said on its own, as phonemes
(``ipa``, given to the voice as Piper's ``[[…]]``) in a few forms – the one in
use (★) and some others ("sː", "sːː", "sə") – and as text (``say``), with what
the voice makes of it, in IPA: text like "sss" mostly comes out as the
letter's name ("es es es"), which is why the phonemes are there. Then the letters' names, and a few words
blended the way the teacher says them. Everything goes into ``out/`` as WAV
files and an index.html to listen through in a browser.

Needs piper-tts (and PyYAML) – not the skill itself, so it can run in any
environment with a Piper voice. For reviewing a language: see
docs/new-language.md.
"""
import argparse
import html
import os
import sys
import wave
from os.path import dirname, join

import yaml

ROOT = dirname(dirname(os.path.abspath(__file__)))
PAUSE = " … "


def phoneme_variants(ipa):
    """The phonemes in use first, then shorter, longer and with a little ə."""
    base = ipa.rstrip("ː")
    out = [ipa, base, base + "ː", base + "ːː", base * 3] + ([] if base.endswith("ə") else [base + "ə"])
    return [v for i, v in enumerate(out) if v and v not in out[:i]]


def variants(sid, say, vowel):
    """The spelling in use first, then others worth hearing."""
    out = [say, sid, sid * 2, sid * 3]
    if not vowel:
        out += [sid + "h", sid + "ə"]
    seen = []
    for v in out:
        if v and v not in seen:
            seen.append(v)
    return seen


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lang")
    ap.add_argument("voice", help="a Piper voice (.onnx, with its .onnx.json beside it)")
    ap.add_argument("out")
    args = ap.parse_args()
    try:
        from piper import PiperVoice
    except ImportError:
        sys.exit("Needs piper-tts: pip install piper-tts")
    with open(join(ROOT, "locale", args.lang, "reading.yaml"), encoding="utf-8") as f:
        data = yaml.safe_load(f)
    voice = PiperVoice.load(args.voice)
    os.makedirs(args.out, exist_ok=True)
    n = 0

    def say(text):
        nonlocal n
        n += 1
        name = f"{n:03d}.wav"
        with wave.open(join(args.out, name), "wb") as w:
            voice.synthesize_wav(text, w)
        ipa = " ".join("".join(p) for p in voice.phonemize(text))
        return name, ipa

    def audio(name):
        return f'<audio controls preload="none" src="{name}"></audio>'

    vowels = set(str(data.get("vowels", "")).split())
    rows = []
    for sid, s in (data.get("sounds") or {}).items():
        s = s or {}
        for v in phoneme_variants(str(s.get("ipa", ""))) if s.get("ipa") else []:
            name, ipa = say(f"[[{v}]]")
            star = " ★" if v == str(s.get("ipa")) else ""
            rows.append(f"<tr><td><b>{html.escape(str(sid))}</b>{star}</td><td>[[{html.escape(v)}]]</td>"
                        f"<td>{html.escape(ipa)}</td><td>{audio(name)}</td></tr>")
        for v in variants(str(sid), str(s.get("say", sid)), str(sid) in vowels):
            name, ipa = say(v)
            star = " ★" if v == str(s.get("say", sid)) and not s.get("ipa") else ""
            rows.append(f"<tr><td><b>{html.escape(str(sid))}</b>{star}</td><td>{html.escape(v)}</td>"
                        f"<td>{html.escape(ipa)}</td><td>{audio(name)}</td></tr>")
    letters = []
    for c, v in (data.get("letters") or {}).items():
        name_ = v["name"] if isinstance(v, dict) else v
        name, ipa = say(str(name_))
        letters.append(f"<tr><td><b>{html.escape(str(c))}</b></td><td>{html.escape(str(name_))}</td>"
                       f"<td>{html.escape(ipa)}</td><td>{audio(name)}</td></tr>")
    blends = []
    sounds = data.get("sounds") or {}
    words = [(w, str(d["sounds"]).split()) for w, d in (data.get("words") or {}).items()
             if d and d.get("sounds")][:12]
    for w, ss in words:
        text = PAUSE.join(str((sounds.get(s) or {}).get("say", s)) for s in ss)
        phon = PAUSE.join(f"[[{(sounds.get(s) or {}).get('ipa')}]]" if (sounds.get(s) or {}).get("ipa")
                          else str((sounds.get(s) or {}).get("say", s)) for s in ss)
        a, _ = say(phon)
        t, _ = say(text)
        b, _ = say(str(w))
        blends.append(f"<tr><td><b>{html.escape(str(w))}</b></td><td>{html.escape(phon)}</td>"
                      f"<td>{audio(a)}</td><td>{audio(t)}</td><td>{audio(b)}</td></tr>")
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Sounds – {args.lang}</title>
<style>body{{font-family:sans-serif;margin:2em;max-width:60em}}td,th{{padding:4px 10px;border-bottom:1px solid #ddd}}
th{{text-align:left}}audio{{height:28px}}</style></head><body>
<h1>How the voice says the sounds – {args.lang}</h1>
<p>★ is what the reading teacher uses now: <code>ipa</code> in reading.yaml, said as phonemes where the voice
takes them (Piper's <code>[[…]]</code>), else <code>say</code> as text. "Voice reads" is what the voice makes of
it, in IPA: text like "sss" mostly comes out as the letter's name ("es es es"). Pick the form that sounds right
and put it in <code>ipa</code>.</p>
<h2>Sounds on their own</h2><table><tr><th>Sound</th><th>Spelling</th><th>Voice reads</th><th></th></tr>
{''.join(rows)}</table>
<h2>Letters' names</h2><table><tr><th>Letter</th><th>Name</th><th>Voice reads</th><th></th></tr>
{''.join(letters)}</table>
<h2>Blending, as the teacher says it</h2><table><tr><th>Word</th><th>Sounds</th><th>As phonemes</th><th>As text</th><th>The word</th></tr>
{''.join(blends)}</table></body></html>"""
    with open(join(args.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", join(args.out, "index.html"), f"({n} recordings)")


if __name__ == "__main__":
    main()

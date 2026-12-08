"""Fill in a language's word list from how the words are pronounced.

    python tools/draft_language.py sv-SE

Write ``locale/<lang>/reading.yaml`` by hand – letters, sounds, the words,
common words, spelling rules, sentences, stories – and list the words plainly
(``ko: {}``). This tool asks espeak-ng how each word is said and fills in
what can be worked out from that:

* ``rhyme`` – words whose endings sound the same from the stressed vowel on
  ("kat", "hat") get the same rhyme, when at least two of them share it;
* ``syllables`` – the word split where a child claps it, when the split by
  the spelling gives as many parts as espeak hears syllables;
* ``sounds`` – sound by sound, when every letter (or letter pair, as the
  sounds' ``written`` say) is one sound that espeak hears too.

A word that already has a field keeps it; nothing is guessed when espeak and
the spelling disagree. The result is a draft: it says ``reviewed: false``
until someone who speaks the language has gone through it
(docs/new-language.md). Needs espeak-ng (``espeak-ng --ipa``).

For a language espeak-ng doesn't have, set ``draft: {espeak: none}`` in the
file: rhymes are then taken from the spelling, from the vowel before the last
one when a word ends in a vowel, n or s (as in Spanish and Galician), else
from the last – and sounds from the spelling alone.
"""
import re
import subprocess
import sys
import unicodedata
from os.path import dirname, join

import yaml

ROOT = dirname(dirname(__file__))
IPA_VOWELS = set("aeiouyæøåɑɐɒɔəɛɜɞɤɨɪɯɵɶʉʊʌʏœɘɚɝ")
MARKS = set("ˈˌːˑ̯̃̊ʰ‿‍͡-")


def espeak(words, voice):
    """How each word is said, in IPA (one espeak run per word: it joins lines)."""
    return [subprocess.run(["espeak-ng", "-q", "--ipa", "-v", voice, w],
                           capture_output=True, text=True, check=True).stdout.strip() for w in words]


def phonemes(ipa):
    """The sounds of an IPA string, without stress and length marks."""
    ipa = unicodedata.normalize("NFD", ipa)
    out = []
    for ch in ipa:
        if ch in MARKS or unicodedata.combining(ch):
            continue
        if ch == "ʃ" and out and out[-1] in ("t", "d"):      # tʃ, dʒ
            out[-1] += ch
            continue
        out.append(ch)
    return out


def nuclei(phs):
    """Syllables heard: runs of vowels."""
    n, prev = 0, False
    for p in phs:
        v = p[0] in IPA_VOWELS
        if v and not prev:
            n += 1
        prev = v
    return n


def rime(ipa):
    """From the stressed vowel to the end: "kˈatən" -> "atən"."""
    ipa = ipa.split()[-1] if ipa.split() else ipa
    stressed = ipa.rsplit("ˈ", 1)[-1]
    phs = phonemes(stressed)
    for i, p in enumerate(phs):
        if p[0] in IPA_VOWELS:
            return "".join(phs[i:])
    return "".join(phs)


def spelled_rime(word, vowels):
    """A rhyme from the spelling, with the stress on the last vowel but one
    when the word ends in a vowel, n or s."""
    groups = [m.start() for m in re.finditer(f"[{re.escape(''.join(vowels))}]+", word)]
    if not groups:
        return word
    i = groups[-2] if len(groups) > 1 and word[-1] in set(vowels) | {"n", "s"} else groups[-1]
    return word[i:]


def tokens(word, sounds):
    """The word as sounds by spelling, longest written form first; None if a
    letter is no sound."""
    by_written = sorted(((str(s.get("written", sid)), str(sid)) for sid, s in sounds.items()), key=lambda x: -len(x[0]))
    out, i = [], 0
    while i < len(word):
        for written, sid in by_written:
            if word.startswith(written, i):
                out.append(sid)
                i += len(written)
                break
        else:
            return None
    return out


def split(word, vowels, units):
    """Syllables by the spelling: a consonant between vowels goes with the
    next one; of two or more, the last goes with it ("kat-ten", "Ap-fel")."""
    parts, i = [], 0
    cells = []
    while i < len(word):                       # letters, with the clusters in units kept together
        for u in sorted(units, key=len, reverse=True):
            if word.startswith(u, i):
                cells.append(u)
                i += len(u)
                break
        else:
            cells.append(word[i])
            i += 1
    kind = ["v" if c[0] in vowels else "c" for c in cells]
    cuts, j = [], 0
    while j < len(cells):
        if kind[j] == "v":
            k = j
            while k < len(cells) and kind[k] == "v":
                k += 1
            m = k
            while m < len(cells) and kind[m] == "c":
                m += 1
            if m < len(cells):                      # another vowel follows
                n = m - k
                cuts.append(k if n <= 1 else m - 1)
            j = m
        else:
            j += 1
    last = 0
    for c in cuts:
        parts.append("".join(cells[last:c]))
        last = c
    parts.append("".join(cells[last:]))
    return [p for p in parts if p]


def plain(value):
    """A value as YAML keeps it: "on" and "no" quoted, or they come back as true and false."""
    if isinstance(value, bool):
        sys.exit(f"a value reads as {value} – quote it in the file (\"on\", \"no\")")
    text = str(value)
    return text if yaml.safe_load(text) == text else f'"{text}"'


def main(lang):
    path = join(ROOT, "locale", lang, "reading.yaml")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    data = yaml.safe_load(text)
    draft = data.get("draft") or {}
    voice = draft.get("espeak", lang.split("-")[0].lower())
    vowels = set(str(data.get("vowels", "")).split())
    units = draft.get("clusters", [])
    sounds = data.get("sounds") or {}
    words = data.get("words") or {}
    names = [str(w) for w in words]
    ipas = espeak(names, voice) if voice != "none" else [""] * len(names)
    if len(ipas) != len(names):
        sys.exit(f"espeak gave {len(ipas)} lines for {len(names)} words")
    rimes = {}
    for w, ipa in zip(names, ipas):
        rimes[w] = rime(ipa) if ipa else spelled_rime(w.lower(), vowels)
    count = {}
    for w in names:
        count[rimes[w]] = count.get(rimes[w], 0) + 1
    given = {}
    for w in names:
        if isinstance(words[w], dict) and words[w].get("rhyme"):
            given.setdefault(rimes[w], words[w]["rhyme"])
    filled = {"rhyme": 0, "syllables": 0, "sounds": 0}
    for w, ipa in zip(names, ipas):
        entry = words[w] if isinstance(words[w], dict) else {}
        if "rhyme" not in entry and count[rimes[w]] > 1 and not draft.get("no_rhymes"):
            # join a group already written by hand when it sounds the same ("Elefant" -> "and")
            entry["rhyme"] = given.get(rimes[w], rimes[w])
            filled["rhyme"] += 1
        phs = phonemes(ipa) if ipa else None
        heard = nuclei(phs) if phs else None
        if "syllables" not in entry:
            parts = split(w.lower(), vowels, units)
            if len(parts) > 1 and (heard is None or len(parts) == heard) and "".join(parts) == w.lower():
                cut, out = 0, []                      # back in the word's own case ("Ti-ger")
                for p in parts:
                    out.append(w[cut:cut + len(p)])
                    cut += len(p)
                entry["syllables"] = "-".join(out)
                filled["syllables"] += 1
        if "sounds" not in entry:
            toks = tokens(w.lower(), sounds)
            ok = toks is not None and 2 <= len(toks) <= 6
            if ok and phs is not None:
                ok = len(toks) == len(phs) and all(
                    phonemes(str(sounds[t].get("ipa", t)))[:1] == [p] or
                    phonemes(str(sounds[t].get("ipa", t)))[:1][0][:1] == p[:1] for t, p in zip(toks, phs))
            if ok:
                entry["sounds"] = " ".join(toks)
                filled["sounds"] += 1
        words[w] = entry
    # write the words back, one a line; comments and the rest of the file as they are
    head, _, tail = text.partition("\nwords:\n")
    rest = re.split(r"\n(?=\S)", tail, maxsplit=1)
    after = ("\n" + rest[1]) if len(rest) > 1 else ""
    lines = []
    for ln in rest[0].splitlines():
        m = re.match(r"  (\S[^:]*):", ln)
        if m and m.group(1) in words:
            inner = ", ".join(f"{k}: {plain(v)}" for k, v in words[m.group(1)].items())
            ln = f"  {m.group(1)}: {{{inner}}}"
        lines.append(ln)
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\nwords:\n" + "\n".join(lines) + "\n" + after)
    print(lang, filled, f"of {len(names)} words")


if __name__ == "__main__":
    main(sys.argv[1])

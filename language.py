"""The words the reading teacher plays with, for one language.

Everything that belongs to a language lives in ``locale/<lang>/reading.yaml``
– never in the code: the vowels, the sounds and how each is said on its own,
the letters' names, and a word list with each word's rhyme, syllables and
sounds. The engines only see a :class:`Bank` and never know which language
it is. A new language is a new ``reading.yaml`` (and its dialogs), reviewed by
someone who speaks it: until then it says ``reviewed: false`` and counts as
beta.

``reading.yaml``::

    reviewed: false
    vowels: a e i o u y æ ø å
    letters: {a: a, b: be, c: se, ...}        # how each letter is named
    sounds:
      s: {say: sss, example: sol}             # said on its own; a word that starts with it
      j: {say: j, example: jul, heard: [jod]}  # more ways a child may say it
    words:
      hus: {rhyme: us, sounds: h u s}         # words with the same rhyme rhyme
      elefant: {syllables: e-le-fant}

Most voices read a consonant on its own as the letter's name ("sss" comes out
as "es es es"), so a sound can also give its ``ipa``: a voice that takes
phonemes (Piper's ``[[sːː]]``) then says the sound itself – the teacher uses
it where the text-to-speech can (see the skill's ``sounds_as_phonemes``).

A sound's ``name`` (what it is called: "m") is the letter's name unless it
says otherwise, ``written`` is how it is written (``sh`` for the English
"sh"), and ``heard`` adds ways a child may say it – its name, the letter and
its example word are always heard.

Word lists of our own are fine here (Apache-2.0). Lists from elsewhere under
CC BY / CC BY-SA belong in a data package – see ovos-teacher-core's DATA.md.
"""
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from os.path import isfile, join
from typing import Dict, List, Optional, Tuple

import yaml

from ovos_teacher_core.speech import find_file, lang_dir

DATA_FILE = "reading.yaml"


def norm(text: str) -> str:
    """A word as it is compared: lower case, letters only."""
    text = unicodedata.normalize("NFC", str(text or "")).casefold()
    return re.sub(r"[^\w\s-]", "", text).strip()


@dataclass(frozen=True)
class Sound:
    id: str
    say: str                 # how it is said on its own, as text: "sss"
    name: str                # what it is called: "s"
    written: str             # how it is written: "s", "sh"
    example: str = ""        # a word it starts: "sol"
    heard: Tuple[str, ...] = ()   # how a child may say it
    ipa: str = ""            # the sound in IPA, for a voice that takes phonemes: "sːː"


@dataclass(frozen=True)
class SpellingRule:
    id: str
    step: int                 # 1 first, then 2, 3 …
    explain: str              # the rule in a sentence, in the language
    words: Tuple[Tuple[str, str], ...] = ()   # (the word, its typical misspelling)


@dataclass(frozen=True)
class Question:
    ask: str                  # the question, in the language
    answer: str
    others: Tuple[str, ...]   # the other answers to choose between
    source: int = 0           # the sentence the answer is in


@dataclass(frozen=True)
class Story:
    id: str
    step: int
    title: str
    text: Tuple[str, ...]     # its sentences
    questions: Tuple[Question, ...] = ()


@dataclass(frozen=True)
class Word:
    text: str
    rhyme: Optional[str] = None
    syllables: Tuple[str, ...] = ()
    sounds: Tuple[str, ...] = ()

    @property
    def first(self) -> Optional[str]:
        return self.sounds[0] if self.sounds else None

    @property
    def last(self) -> Optional[str]:
        return self.sounds[-1] if self.sounds else None


class Bank:
    """One language's letters, sounds and words, as the engines see them."""

    def __init__(self, data: dict, lang: str = ""):
        self.lang = lang
        self.reviewed = bool(data.get("reviewed"))
        self.vowels = set(_split(data.get("vowels", "")))
        self.silent_final_e = bool(data.get("silent_final_e"))
        self.letters: Dict[str, str] = {}             # letter -> its name
        self.letter_examples: Dict[str, str] = {}     # letter -> a word it starts
        for k, v in (data.get("letters") or {}).items():
            v = v if isinstance(v, dict) else {"name": v}
            self.letters[str(k)] = str(v.get("name", k))
            if v.get("example"):
                self.letter_examples[str(k)] = str(v["example"])
        self.letter_order: List[str] = _split(data.get("letter_order", "")) or list(self.letters)
        self.look_alike = {(p[0], p[1]) for p in _split(data.get("look_alike", [])) if len(p) == 2}
        self.look_alike |= {(b, a) for a, b in self.look_alike}
        self.sounds: Dict[str, Sound] = {}
        for sid, s in (data.get("sounds") or {}).items():
            sid, s = str(sid), s or {}
            name = str(s.get("name") or self.letters.get(sid, sid))
            heard = {norm(h) for h in [sid, name, s.get("say", ""), *s.get("heard", [])] if h}
            self.sounds[sid] = Sound(sid, str(s.get("say", sid)), name, str(s.get("written", sid)),
                                     str(s.get("example", "")), tuple(sorted(heard)), str(s.get("ipa", "")))
        words = []
        for text, w in (data.get("words") or {}).items():
            w = w or {}
            syl = tuple(p for p in str(w.get("syllables", "")).split("-") if p)
            sounds = tuple(_split(w.get("sounds", "")))
            unknown = [s for s in sounds if s not in self.sounds]
            if unknown:
                raise ValueError(f"{lang}: {text} has sounds {unknown} that are not in sounds:")
            words.append(Word(str(text), w.get("rhyme"), syl, sounds))
        self.words: List[Word] = sorted(words, key=lambda w: w.text)
        # the most common words, known at a glance, by step: {1: [...], 2: [...]}
        self.common_words: Dict[int, List[str]] = {int(k): [str(w) for w in v]
                                                   for k, v in (data.get("common_words") or {}).items()}
        self.sentences: Dict[int, List[str]] = {int(k): [str(x) for x in v]
                                                 for k, v in (data.get("sentences") or {}).items()}
        self.spelling_rules: List[SpellingRule] = [
            SpellingRule(str(r["id"]), int(r.get("step", 1)), str(r.get("explain", "")),
                         tuple((str(k), str(v)) for k, v in (r.get("words") or {}).items()))
            for r in data.get("spelling_rules") or []]
        self.stories: List[Story] = [
            Story(str(st["id"]), int(st.get("step", 1)), str(st.get("title", "")),
                  tuple(str(x) for x in st.get("text") or []),
                  tuple(Question(str(q["ask"]), str(q["answer"]), tuple(str(o) for o in q.get("others") or []),
                                 int(q.get("from", 0)))
                        for q in st.get("questions") or []))
            for st in data.get("stories") or []]
        self.credits: List[str] = list(data.get("credits") or [])
        self._by_text = {norm(w.text): w for w in self.words}

    # ---- words -----------------------------------------------------------
    def word(self, text: str) -> Optional[Word]:
        return self._by_text.get(norm(text))

    def rhymes(self, word: Word) -> List[Word]:
        """The other words in the list that rhyme with ``word``."""
        if not word.rhyme:
            return [w for w in self.words if w != word and self._rime(w.text) == self._rime(word.text)
                    and not w.rhyme]
        return [w for w in self.words if w.rhyme == word.rhyme and w != word]

    def alike(self, a: str, b: str) -> bool:
        """Do two words rhyme? The list decides when it knows both words;
        otherwise they rhyme when they are written alike from the last vowel
        on ("hus", "krus") – made-up words count, as in any rhyming game."""
        if norm(a) == norm(b) or not norm(a) or not norm(b):
            return False
        wa, wb = self.word(a), self.word(b)
        if wa and wb and wa.rhyme and wb.rhyme:
            return wa.rhyme == wb.rhyme
        known = wa if wa and wa.rhyme else wb if wb and wb.rhyme else None
        if known and any(norm(w.text) in (norm(a), norm(b)) for w in self.rhymes(known)):
            return True
        return self._rime(a) == self._rime(b) != ""

    def _rime(self, text: str) -> str:
        """The written ending from the last vowel on: "hus" -> "us", "cake" -> "ake"."""
        t = norm(text).split(" ")[-1] if norm(text) else ""
        core = t
        if self.silent_final_e and len(t) > 2 and t.endswith("e") and t[-2] not in self.vowels:
            core = t[:-1]
        i = len(core) - 1
        while i >= 0 and core[i] not in self.vowels:
            i -= 1
        if i < 0:
            return ""
        while i > 0 and core[i - 1] in self.vowels:
            i -= 1
        return t[i:]

    def count(self, word) -> int:
        """Syllables in a word: from the list, else guessed from its vowels."""
        w = word if isinstance(word, Word) else self.word(word)
        if w and w.syllables:
            return len(w.syllables)
        return self.guess_syllables(word.text if isinstance(word, Word) else word)

    def guess_syllables(self, text: str) -> int:
        """Vowel groups, less a silent final e ("cake") – a guess, not a rule."""
        t = norm(text)
        if self.silent_final_e and len(t) > 2 and t.endswith("e") and t[-2] not in self.vowels \
                and not t.endswith("le"):
            t = t[:-1]
        groups = re.findall("[" + re.escape("".join(sorted(self.vowels))) + "]+", t) if self.vowels else []
        return max(1, len(groups))

    def phonetic(self, word: Word) -> bool:
        """Is the word written sound by sound ("sol": s-o-l)? Only those are blended."""
        return bool(word.sounds) and "".join(self.sounds[s].written for s in word.sounds) == norm(word.text)

    # ---- letters and sounds ------------------------------------------------
    def letter_heard(self, utterance: str, options: List[str]) -> Optional[str]:
        """Which of the letters ``options`` a child said – by its example word
        ("som i mor"), its name or the letter itself, in that order: the "i"
        of "som i" is not the letter i."""
        return _heard(utterance, {c: ([self.letter_examples.get(c, "")], [self.letters.get(c, c)], [c])
                                  for c in options})

    def spelled(self, utterance: str) -> Optional[str]:
        """A word spelled out letter by letter – "kå a te" -> "kat" – or None."""
        by_name = {norm(n): c for c, n in self.letters.items()}
        by_name.update({c: c for c in self.letters})
        said = norm(utterance).replace(",", " ").split()
        if len(said) < 2 or not all(s in by_name for s in said):
            return None
        return "".join(by_name[s] for s in said)

    def sound_heard(self, utterance: str, options: List[str]) -> Optional[str]:
        """Which of the sounds ``options`` a child said – by its example word,
        how it sounds or what it is called."""
        return _heard(utterance, {sid: ([self.sounds[sid].example], list(self.sounds[sid].heard), [])
                                  for sid in options if sid in self.sounds})

def _heard(utterance: str, ways: Dict[str, tuple]) -> Optional[str]:
    """The option said, trying the surest ways of saying it first; the last
    one said wins when a child corrects themselves."""
    said = norm(utterance).split()
    for rank in range(3):
        found = [(max(i for i, w in enumerate(said) if w in words), opt)
                 for opt, tiers in ways.items()
                 for words in [{norm(x) for x in tiers[rank] if x}] if words & set(said)]
        if found:
            return max(found)[1]
    return None


def _split(value) -> List[str]:
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return [v for v in str(value or "").split() if v]


@lru_cache(maxsize=None)
def load(locale_root: str, lang: str) -> Optional[Bank]:
    """The bank for a language, or None if the language has no reading.yaml.

    A data package with its own licence (ovos-teacher-core's DATA.md) can add
    words for a language: one registered as ``reading-<lang>`` (``reading-da-dk``)
    with a ``reading.yaml`` in its path. Its words, common words and spelling
    rules are added to ours, and its credit is kept in ``Bank.credits``."""
    d = lang_dir(locale_root, lang)
    path = find_file(d, DATA_FILE) if d else None
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return Bank(merge(data, _package(lang)), lang)


def _package(lang: str) -> Optional[dict]:
    try:
        from ovos_teacher_core import data as packages
        found = packages.get(f"reading-{lang.lower()}")
    except Exception:  # noqa: BLE001 – no data packages is fine
        return None
    if not found or not isfile(join(found["path"], DATA_FILE)):
        return None
    with open(join(found["path"], DATA_FILE), encoding="utf-8") as f:
        extra = yaml.safe_load(f) or {}
    extra["credits"] = [found.get("credit", "")]
    return extra


def merge(ours: dict, extra: Optional[dict]) -> dict:
    """Our data with a data package's added: its words beside ours (ours win),
    its common words, sentences, spelling rules and stories after ours."""
    if not extra:
        return ours
    out = dict(ours)
    out["words"] = {**(extra.get("words") or {}), **(ours.get("words") or {})}
    common = {int(k): list(v) for k, v in (ours.get("common_words") or {}).items()}
    for k, v in (extra.get("common_words") or {}).items():
        common.setdefault(int(k), [])
        common[int(k)] += [w for w in v if w not in common[int(k)]]
    out["common_words"] = common
    sentences = {int(k): list(v) for k, v in (ours.get("sentences") or {}).items()}
    for k, v in (extra.get("sentences") or {}).items():
        sentences.setdefault(int(k), [])
        sentences[int(k)] += [x for x in v if x not in sentences[int(k)]]
    out["sentences"] = sentences
    out["spelling_rules"] = list(ours.get("spelling_rules") or []) + list(extra.get("spelling_rules") or [])
    out["stories"] = list(ours.get("stories") or []) + list(extra.get("stories") or [])
    out["credits"] = extra.get("credits", [])
    return out


def vocab(locale_root: str, lang: str, name: str) -> List[str]:
    """The phrases in ``locale/<lang>/<name>.voc``, lower case."""
    d = lang_dir(locale_root, lang)
    path = find_file(d, f"{name}.voc") if d else None
    if not path:
        return []
    with open(path, encoding="utf-8") as f:
        return [ln.strip().lower() for ln in f if ln.strip() and not ln.startswith("#")]


def templates(locale_root: str, lang: str, name: str) -> List["re.Pattern"]:
    """The lines of ``locale/<lang>/<name>.intent`` as patterns that catch
    their ``{word}``: "hvad rimer på {word}" catches "kat". ``(a|b|)`` works
    as in any OpenVoiceOS intent file."""
    d = lang_dir(locale_root, lang)
    path = find_file(d, f"{name}.intent") if d else None
    if not path:
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip().lower()
            if not line or line.startswith("#"):
                continue
            rx = re.escape(line)
            rx = rx.replace(r"\(", "(?:").replace(r"\)", ")").replace(r"\|", "|")
            rx = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>[\\w-]+)", rx)
            rx = re.sub(r"(\\ | )+", r"\\s*", rx)
            out.append(re.compile(rf"\b{rx}\s*$"))
    return out

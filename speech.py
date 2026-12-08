"""How the reading teacher says and writes its values.

Sounds are said the way they sound – as phonemes ("[[sːː]]") where the voice
takes them, else as text ("sss") – and written as letters;
syllables are said with a pause between them ("e … le … fant") and written
with dots ("e · le · fant"); a choice of words is said "mus, hus or sol". The
words for "or" and "as in" come from the teacher's dialogs, the sounds from
the language's reading.yaml – nothing here knows a language.
"""
from typing import Callable, Optional

from .engines.letters import LETTER
from .language import Bank

PAUSE = " … "


class ReadingSpeech:
    def __init__(self, bank: Bank, line: Callable[..., str], phonemes: bool = False):
        self.bank = bank
        self.line = line          # a dialog line: line("word_or")
        self.phonemes = phonemes  # the voice takes [[IPA]]: say sounds as sounds, not letters' names

    def sound(self, sid) -> str:
        """A sound as it is said on its own."""
        s = self.bank.sounds[sid]
        return f"[[{s.ipa}]]" if self.phonemes and s.ipa else s.say

    def _join(self, items, word="word_or") -> str:
        items = [str(i) for i in items]
        if len(items) < 2:
            return "".join(items)
        return f'{", ".join(items[:-1])} {self.line(word)} {items[-1]}'

    def _sound_id(self, value) -> bool:
        # a sound on its own – not a word that happens to look like one ("ø")
        return isinstance(value, str) and value in self.bank.sounds and self.bank.word(value) is None

    def _letter(self, value):
        """A letter's name: "letter:m" or, in a letter field, "m" -> "æm"."""
        c = value[len(LETTER):] if isinstance(value, str) and value.startswith(LETTER) else value
        return self.bank.letters.get(c, c)

    def say(self, value, field: str) -> Optional[str]:
        b = self.bank
        if isinstance(value, str) and value.startswith(LETTER):
            return self._letter(value)
        if field in ("letter", "start"):
            return self._letter(value)
        if field == "letter_options" and isinstance(value, list):
            return self._join([self.line("letter_with_example", {"letter": self._letter(c),
                                                                 "example": b.letter_examples.get(c[len(LETTER):], "")})
                               if b.letter_examples.get(c[len(LETTER):]) else self._letter(c) for c in value])
        if field == "spelled" and isinstance(value, list):
            return ", ".join(self._letter(c) for c in value)
        if field == "examples" and isinstance(value, list):
            return self._join(value)
        if field == "spellings" and isinstance(value, list):
            return self._join([" ".join(self._letter(c) for c in letters) for letters in value])
        if field == "place" and isinstance(value, int):
            return self.line(f"place_{value}")
        if field == "sounds" and isinstance(value, list):
            return PAUSE.join(self.sound(s) for s in value)
        if field == "parts" and isinstance(value, list):
            return PAUSE.join(value)
        if field == "words" and isinstance(value, list):
            return self._join(value)
        if field == "rhymes" and isinstance(value, list):
            return self._join(value, "word_and")
        if field == "letters" and isinstance(value, list):
            return ", ".join(value)
        if field == "sound_options" and isinstance(value, list):
            return self._join([self.line("sound_with_example", {"sound": self.sound(s),
                                                                "example": b.sounds[s].example})
                               for s in value])
        if field in ("sound", "first") and value in b.sounds:
            return self.sound(value)
        if field in ("answer", "given"):
            if value in ("yes", "no"):
                return self.line(f"choice_{value}")
            if self._sound_id(value):
                return self.sound(value)
        return None

    def write(self, value, field: str) -> Optional[str]:
        b = self.bank
        if isinstance(value, str) and value.startswith(LETTER):
            return value[len(LETTER):]
        if field == "letter_options" and isinstance(value, list):
            return " / ".join(c[len(LETTER):] for c in value)
        if field == "spelled" and isinstance(value, list):
            return " ".join(value)
        if field == "examples" and isinstance(value, list):
            return ", ".join(value)
        if field == "spellings" and isinstance(value, list):
            return " / ".join("".join(letters) for letters in value)
        if field == "place" and isinstance(value, int):
            return self.line(f"place_{value}")
        if field == "sounds" and isinstance(value, list):
            return " – ".join(b.sounds[s].written for s in value)
        if field == "parts" and isinstance(value, list):
            return " · ".join(value)
        if field in ("words", "rhymes", "letters") and isinstance(value, list):
            return ", ".join(str(v) for v in value)
        if field == "sound_options" and isinstance(value, list):
            return " / ".join(b.sounds[s].written for s in value)
        if field in ("sound", "first") and value in b.sounds:
            return b.sounds[value].written
        if field in ("answer", "given"):
            if value in ("yes", "no"):
                return self.line(f"choice_{value}")
            if self._sound_id(value):
                return b.sounds[value].written
        if isinstance(value, str):
            return value               # a word is written as it is
        return None

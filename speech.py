"""How the reading teacher says and writes its values.

Sounds are said the way they sound ("sss", "mmm") and written as letters;
syllables are said with a pause between them ("e … le … fant") and written
with dots ("e · le · fant"); a choice of words is said "mus, hus or sol". The
words for "or" and "as in" come from the teacher's dialogs, the sounds from
the language's reading.yaml – nothing here knows a language.
"""
from typing import Callable, Optional

from .language import Bank

PAUSE = " … "


class ReadingSpeech:
    def __init__(self, bank: Bank, line: Callable[..., str]):
        self.bank = bank
        self.line = line          # a dialog line: line("word_or")

    def _join(self, items, word="word_or") -> str:
        items = [str(i) for i in items]
        if len(items) < 2:
            return "".join(items)
        return f'{", ".join(items[:-1])} {self.line(word)} {items[-1]}'

    def _sound_id(self, value) -> bool:
        # a sound on its own – not a word that happens to look like one ("ø")
        return isinstance(value, str) and value in self.bank.sounds and self.bank.word(value) is None

    def say(self, value, field: str) -> Optional[str]:
        b = self.bank
        if field == "sounds" and isinstance(value, list):
            return PAUSE.join(b.sounds[s].say for s in value)
        if field == "parts" and isinstance(value, list):
            return PAUSE.join(value)
        if field == "words" and isinstance(value, list):
            return self._join(value)
        if field == "rhymes" and isinstance(value, list):
            return self._join(value, "word_and")
        if field == "letters" and isinstance(value, list):
            return ", ".join(value)
        if field == "sound_options" and isinstance(value, list):
            return self._join([self.line("sound_with_example", {"sound": b.sounds[s].say,
                                                                "example": b.sounds[s].example})
                               for s in value])
        if field in ("sound", "first") and value in b.sounds:
            return b.sounds[value].say
        if field == "start" and isinstance(value, str):
            return b.letters.get(value, value)
        if field in ("answer", "given"):
            if value in ("yes", "no"):
                return self.line(f"choice_{value}")
            if self._sound_id(value):
                return b.sounds[value].say
        return None

    def write(self, value, field: str) -> Optional[str]:
        b = self.bank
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

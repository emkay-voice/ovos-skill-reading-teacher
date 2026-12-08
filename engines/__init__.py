"""The reading teacher's engines: the sound games, which need no screen –
rhymes, syllables, first and last sound, blending – and letters, reading words
and dictation, which need a screen (or, for dictation, spelling out loud)."""
from typing import Callable, List

from ..language import Bank
from .blending import Blending
from .dictation import Dictation
from .letters import Letters
from .read_word import ReadWord
from .rhyme import Rhyme
from .sounds import Sounds
from .syllables import Syllables

ENGINES = (Rhyme, Syllables, Sounds, Blending, Letters, ReadWord, Dictation)


def all_engines(bank: Callable[[], Bank]) -> List:
    """Every engine, reading its words from ``bank()`` – the bank for the
    language being taught."""
    return [e(bank) for e in ENGINES]

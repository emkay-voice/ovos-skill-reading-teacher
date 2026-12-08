"""The reading teacher's engines. Milestone 1: the sound games, which need no
screen – rhymes, syllables, first and last sound, and blending."""
from typing import Callable, List

from ..language import Bank
from .blending import Blending
from .rhyme import Rhyme
from .sounds import Sounds
from .syllables import Syllables

ENGINES = (Rhyme, Syllables, Sounds, Blending)


def all_engines(bank: Callable[[], Bank]) -> List:
    """Every engine, reading its words from ``bank()`` – the bank for the
    language being taught."""
    return [e(bank) for e in ENGINES]

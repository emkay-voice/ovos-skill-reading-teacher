"""What the reading teacher's engines share.

An engine knows no language. It gets a function that returns the
:class:`~ovos_skill_reading_teacher.language.Bank` for the language being
taught right now – its words, rhymes, syllables and sounds – and makes its
problems from that. The same engine plays rhymes in Danish and in English.
"""
from typing import Callable, List

from ovos_teacher_core.engine import VOICE, Engine

from ..language import Bank, Word


class WordEngine(Engine):
    voice_fit = VOICE          # the sound games need no screen

    def __init__(self, bank: Callable[[], Bank]):
        self._bank = bank

    @property
    def bank(self) -> Bank:
        return self._bank()

    def near(self, problem, answer) -> bool:
        # one letter off is another word here ("sol", "sal"): nearly only
        # when the engine says so (Problem.nearly)
        return False


def pick(rng, words: List[Word], n: int, avoid=()) -> List[Word]:
    """Up to ``n`` different words from ``words``, none of them in ``avoid``."""
    pool = [w for w in words if w not in avoid]
    return rng.sample(pool, min(n, len(pool)))


def need(items, n: int, what: str):
    if len(items) < n:
        raise ValueError(f"the word list has too few {what} ({len(items)}, needs {n})")
    return items

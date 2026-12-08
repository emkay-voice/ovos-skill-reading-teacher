"""The reading teacher's engines: the sound games, which need no screen –
rhymes, syllables, first and last sound, blending – and letters, reading words
and dictation, which need a screen (or, for dictation, spelling out loud) –
the most common words and spelling rules, sentences read word by word,
and short stories – heard or read – with questions."""
from typing import Callable, List

from ..language import Bank
from .blending import Blending
from .common_words import CommonWords
from .comprehension import Listening, ReadingComprehension
from .dictation import Dictation
from .letters import Letters
from .read_sentence import ReadSentence
from .read_word import ReadWord
from .rhyme import Rhyme
from .segmenting import Segmenting
from .spelling import Spelling
from .sounds import Sounds
from .syllables import Syllables

ENGINES = (Rhyme, Syllables, Sounds, Blending, Segmenting, Letters, ReadWord, Dictation, CommonWords, Spelling,
           ReadSentence, Listening, ReadingComprehension)


def all_engines(bank: Callable[[], Bank]) -> List:
    """Every engine, reading its words from ``bank()`` – the bank for the
    language being taught."""
    return [e(bank) for e in ENGINES]

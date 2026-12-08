"""The reading teacher: sounds, letters and words, from pre-school on.

Built on ovos-teacher-core, which does the teaching – the lesson (I show you,
we do one together, you practise), quick practice, the quiz, levels, reviews
and learners. This skill brings the reading: the engines, the words of each
language (locale/<lang>/reading.yaml), how sounds are said and answers heard.

The sound games – rhymes, syllables, the first and last sound, blending – need
no screen. Letters and reading words do; on a device without one the teacher
plays a sound game instead. Dictation is typed, or spelled out loud.
"""
from os.path import dirname, join

from ovos_teacher_core.engine import SCREEN
from ovos_teacher_core.lesson import Lesson
from ovos_teacher_core.skill import TeacherSkill
from ovos_teacher_core.speech import Renderer
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements

from . import drawing, language
from .answers import WRITTEN, Reading
from .engines import all_engines
from .engines.letters import LETTER
from .speech import ReadingSpeech

FALLBACK = "en-US"
#: the engine a concept's example comes from
CONCEPT_ENGINES = {"rhyme": "rhyme", "syllable": "syllables", "vowel": None, "consonant": None,
                   "silent_letter": "spelling"}
#: text-to-speech that takes phonemes as [[IPA]] – sounds are then said as sounds
#: (sss, mmm), not as the letters' names a voice reads "s" and "m" as
PHONEME_TTS = ("ovos-tts-plugin-piper-browser",)
#: the game offered after an answer in the pipeline
QA_GAMES = {"rhyme": "rhyme", "rhyme_pair": "rhyme", "syllables": "syllables", "spell": "dictation"}


class ReadingTeacherSkill(TeacherSkill):
    teacher_id = "reading"

    @classproperty
    def runtime_requirements(self):
        # everything happens on the device: no network needed at any time
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    @property
    def curriculum_dir(self):
        return join(dirname(__file__), "curriculum")

    @property
    def locale_root(self):
        return join(dirname(__file__), "locale")

    # ---- the language being taught ------------------------------------------
    def reading(self, lang=None) -> Reading:
        """The words and the ways of hearing them, for a language – English
        when a language has no words yet."""
        lang = lang or self.lang
        if not hasattr(self, "_readings"):
            self._readings = {}
        if lang not in self._readings:
            has = language.load(self.locale_root, lang) is not None
            self._readings[lang] = Reading(self.locale_root, lang if has else FALLBACK)
        return self._readings[lang]

    def make_engines(self):
        # the engines read the words of whatever language is spoken right now
        return all_engines(lambda: self.reading().bank)

    @property
    def sounds_as_phonemes(self) -> bool:
        """Say sounds as phonemes ([[sːː]])? "auto" (the default): when the
        text-to-speech is one that takes them."""
        choice = self.settings.get("sounds_as_phonemes", "auto")
        if choice != "auto":
            return bool(choice)
        try:
            from ovos_config import Configuration
            return Configuration().get("tts", {}).get("module", "") in PHONEME_TTS
        except Exception:
            return False

    def _speech(self, lang) -> ReadingSpeech:
        if not hasattr(self, "_speeches"):
            self._speeches = {}
        key = (lang, self.sounds_as_phonemes)
        if key not in self._speeches:
            words = Renderer(lang, [self.locale_root])
            self._speeches[key] = ReadingSpeech(self.reading(lang).bank, words.line, phonemes=key[1])
        return self._speeches[key]

    def say_value(self, value, field, lang):
        return self._speech(lang).say(value, field)

    def write_value(self, value, field, lang):
        return self._speech(lang).write(value, field)

    def draw_board(self, board):
        # a letter big, a word with its sounds lighting up as it is sounded out
        return drawing.draw(board) or super().draw_board(board)

    # ---- the screen, and written answers -------------------------------------
    @property
    def has_screen(self) -> bool:
        """Can the learner see the board? Letters and reading words need it."""
        return self.gui is not None and bool(getattr(self.gui, "connected", False)) \
            and self.settings.get("show_board", True)

    def _voice_only(self, eid) -> bool:
        return eid in self.engines and self.engines[eid].voice_fit == SCREEN and not self.has_screen

    def choose(self, learner):
        # without a screen, only the games that need none
        if self.has_screen:
            return super().choose(learner)
        everything = self.engines
        self.engines = {k: e for k, e in everything.items() if e.voice_fit != SCREEN}
        try:
            return super().choose(learner)
        finally:
            self.engines = everything

    def _screen_game_asked(self, message) -> bool:
        eid = self.topic_in(" ".join(str(message.data.get(k) or "") for k in ("topic", "utterance")))
        if self._voice_only(eid):
            self._say("needs_screen")
            return True
        return False

    def handle_lesson(self, message):
        if self._screen_game_asked(message):
            message.data["topic"], message.data["utterance"] = "", ""
        super().handle_lesson(message)

    def handle_quick(self, message):
        if self._screen_game_asked(message):
            message.data["topic"], message.data["utterance"] = "", ""
        super().handle_quick(message)

    def say(self, text, lang=None, expect_response=False, wait=True, answer_lang=None, answer_mode=None, meta=None):
        # dictation is answered in writing: a keyboard opens where there is one
        # (spelling it out loud works too). TODO: teacher-core could take this
        # from the problem itself.
        if expect_response and answer_mode is None:
            p = getattr(getattr(self, "_session", None), "last_problem", None)
            if p is not None and p.question in WRITTEN:
                answer_mode = "either"
        return super().say(text, lang=lang, expect_response=expect_response, wait=wait,
                           answer_lang=answer_lang, answer_mode=answer_mode, meta=meta)

    def parse_answer(self, utterance, problem, lang):
        engine = self.engines.get(problem.engine) if problem is not None else None
        return self.reading(lang).answer(utterance, problem, engine)

    # ---- words and questions -------------------------------------------------
    def concept(self, utterance):
        # "hvad er en stavelse": explained, with an example to try
        found = self.reading().concept(utterance or "")
        return (found, CONCEPT_ENGINES[found]) if found else None

    def answer_question(self, utterance):
        """ "Hvad rimer på kat?", "hvor mange stavelser er der i elefant?",
        "hvordan staves rytme?" – answered from the word list, with an offer
        to play the game afterwards."""
        rd = self.reading()
        q = rd.question(utterance or "")
        if not q:
            return None
        word, r, b = q["word"], self._teacher().renderer, rd.bank
        kind, conf, offer = q["kind"], 0.9, True
        if kind == "rhyme":
            rhymes, sure = rd.rhymes_for(word)
            if not rhymes:
                return None
            answer, conf = r.line("qa_rhymes", {"word": word, "rhymes": rhymes}), 0.9 if sure else 0.7
        elif kind == "rhyme_pair":
            other = q["other"]
            if b.alike(word, other):
                answer = r.line("qa_rhyme_pair_yes", {"word": word, "other": other})
            else:
                rhymes, _ = rd.rhymes_for(word, 1)
                answer = r.line("qa_rhyme_pair_no", {"word": word, "other": other, "example": rhymes[0]}) \
                    if rhymes else r.line("qa_rhyme_pair_no_plain", {"word": word, "other": other})
            conf = 0.9 if b.word(word) and b.word(other) else 0.7
        elif kind == "syllables":
            w = b.word(word)
            if w and w.syllables:
                answer = r.line("qa_syllables", {"word": word, "count": len(w.syllables), "parts": list(w.syllables)})
            else:
                answer, conf = r.line("qa_syllables_guess", {"word": word, "count": b.guess_syllables(word)}), 0.6
        elif kind == "letter_count":
            letters = [c for c in language.norm(word) if c.isalpha()]
            answer, offer = r.line("qa_letter_count", {"word": word, "count": len(letters), "spelled": letters}), False
        elif kind in ("letter_after", "letter_before"):
            alphabet = list(b.letters)
            letter = b.letter_heard(word, alphabet)
            i = alphabet.index(letter) if letter else -1
            j = i + (1 if kind == "letter_after" else -1)
            if i < 0 or not 0 <= j < len(alphabet):
                return None
            answer, offer = r.line(f"qa_{kind}", {"letter": LETTER + letter, "next": LETTER + alphabet[j]}), False
        else:
            # TODO: teacher-core's shared spelling helper, when it comes
            answer = r.line("qa_spell", {"word": word, "spelled": list(language.norm(word))})
        if not offer:
            return {"answer": answer, "conf": conf}
        return {"answer": answer, "conf": conf, "offer": f"qa_offer_{kind.split('_')[0]}",
                "offer_data": {"word": word}, "engine": QA_GAMES[kind]}

    def after_answer(self, data):
        # "ja" to "skal vi lege rimeleg?": a lesson in that game
        eid = data.get("engine")
        if eid not in self.engines:
            return super().after_answer(data)
        learner = self._learner()
        if learner:
            self.run(Lesson(self._teacher(), learner, eid))

# Adding a language

The reading teacher's games know no language. A language is two things in
`locale/<lang>/` (for example `sv-SE`):

1. **`reading.yaml`** – the letters, the sounds and the words.
2. **The dialogs** – what Emkay says (`.dialog`, `.voc`, `.intent`), as in
   any OpenVoiceOS skill. They are translated in OVOS Localize like any
   other skill's.

The dialogs can be translated by anyone. `reading.yaml` can't: sounds,
rhymes, syllables and spelling rules are the language itself, and a
machine gets them wrong. **It needs someone who speaks the language and
knows how children learn to read in it.** Until that person has looked it
over it says `reviewed: false`, and the language is beta.

## reading.yaml, part by part

Copy `locale/en-US/reading.yaml` or `locale/da-DK/reading.yaml` and change
everything. Each part makes some of the games work; a part left out just
leaves those games out.

| Part | What | Games |
|---|---|---|
| `vowels` | the vowel letters | rhymes and syllables of words not on the list |
| `silent_final_e` | `true` if a final e is often silent (English) | the same |
| `letter_order`, `letters` | the order letters are taught in; each letter's name and a word that starts with it | letters, spelling out loud, "which letter comes after" |
| `look_alike` | letters that are mixed up (`bd`, `pq`) | letters |
| `sounds` | each sound: how it is said on its own – as phonemes (`ipa`) and as text (`say`) – how it is written, a word it starts | first and last sound, blending, splitting words, reading words |
| `words` | words with their rhyme, syllables and sounds | rhymes, syllables, sounds, blending, reading words, dictation |
| `common_words` | the most common words, in steps | common words |
| `spelling_rules` | each rule: a step, an explanation, words with their typical misspelling | spelling rules |
| `sentences` | sentences to read aloud, in steps | reading sentences |
| `stories` | short stories, each with questions, the answer, the other choices and the sentence it is in | listening, comprehension |

What to look out for:

- **Sounds said on their own.** Most voices read a consonant written on its
  own as the letter's name: "sss" comes out as "es es es". So each sound
  has `ipa` – the sound in IPA, which a voice that takes phonemes says as
  the sound itself (Piper's `[[sːː]]`) – and `say`, the text used where the
  voice takes no phonemes. Listen to them with the language's voice:

  ```
  python tools/listen.py sv-SE path/to/sv_SE-nst-medium.onnx sounds-sv/
  ```

  says every sound in a few forms, the letters' names and some blended
  words, and writes a page to listen through and pick from.
- **Rhymes.** Words with the same `rhyme` rhyme. Group by how they sound,
  not how they are written (English *bear* and *chair*).
- **Sounds of a word.** `sounds: s o l` – one entry per sound, not per
  letter (*ship* is `sh i p`). Only words whose sounds, written, give the
  word are used for blending and reading.
- **Commands.** No word, sentence or answer may be one of the commands
  a child says in a lesson ("stop", "yes", "next" – teacher-core's `.voc`
  files): it would end the lesson. The tests check it.
- **Our own lists.** Write the lists yourself. A frequency list or a
  pronunciation dictionary from elsewhere is usually CC BY or CC BY-SA and
  can't go in this code – it goes in a data package (below).

## A head start from espeak-ng

Write the word list plainly – rhyme groups you know, the syllables of the
long words, the sounds of the short ones – and let

```
python tools/draft_language.py sv-SE
```

fill in the rest from how espeak-ng says each word: a word joins a rhyme
group when it ends the same from the stressed vowel on (*Elefant* joins
*Hand* and *Sand*), gets its syllables when the spelling splits into as
many parts as espeak hears, and its sounds when every letter (or letter
pair) is one sound espeak hears too. What you wrote is never changed, and
nothing is guessed when espeak and the spelling disagree. For a language
espeak-ng doesn't have, put `draft: {espeak: none}` in the file (Galician
does): rhymes then come from the spelling. Values YAML would read as
`true`/`false` – a rhyme or sound called `on` or `no` – must be quoted;
the tool stops if one isn't.

## Try it

```
python tools/transcript.py sv-SE > sv.md
```

plays every game at every level as text. Read it through: is this what a
teacher would say, and are the answers right? Then run the tests with the
language added to `LANGS` in `tests/test_reading.py`:

```
pytest tests
```

When someone who speaks the language has gone through it, set
`reviewed: true`.

## A data package

A bigger word list, frequency list or more stories under their own licence
go in a separate package (see ovos-teacher-core's
[DATA.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/DATA.md)),
registered as `reading-<lang>` (lower case: `reading-sv-se`) with a
`reading.yaml` in its path. Its words, common words, sentences, spelling
rules and stories are added to the ones here; ours win where both have a
word.

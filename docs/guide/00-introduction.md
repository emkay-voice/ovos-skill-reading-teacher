# Emkay's reading teacher

*A guide for teachers, pedagogues and parents – what it does, how it teaches, and what it does not do.*

Emkay is a voice assistant with a face, built on OpenVoiceOS, the open-source voice platform. It runs in a web browser on a tablet, a phone or a computer, and on small home devices. Its reading teacher is a skill: something a child says "let's play sound games" or "let's read words" to.

This guide is written for the people who know how children learn to read, so it tries to be concrete. Almost everything in it – the games, their levels, the lessons as they go, the boards, the mistakes the teacher recognises, the questions it answers – is **made from the teacher itself** by a script in the repository (`tools/make_guide.py`). When the teacher changes, the guide is made again.

## What it is

- **A patient reading helper for one child at a time** (or a little quiz for two or more), from pre-school to the first school years.
- **It starts where reading starts – with sounds.** Rhymes, clapping syllables, the first and the last sound of a word, blending sounds into a word, splitting a word into sounds, and listening to a short story. These are done out loud, long before a child reads, so they need **no screen**: they work on a speaker in the kitchen or in the car.
- **With a screen it goes on to reading.** Letters, reading words aloud – Emkay hears the child read – the most common words, sentences read word by word, reading a short story and answering about it. With a keyboard, or by spelling out loud: dictation and spelling rules.
- **Three phases in every lesson**: *I show you – we do one together – you try.*
- **It knows the typical mistakes**: a word that starts alike when a rhyme was asked for, letters counted instead of claps or sounds, b for d, the misspelling that breaks a spelling rule, an answer from the wrong part of the story. Each gets a word of its own before the child tries again.
- **Adaptive**: it starts each child at their grade, moves up and down, and brings mastered games back after a while.
- **On the device**: the child's progress is kept on the device. Nothing is sent anywhere.

## What it is not

- It is **not a replacement for a teacher** or for reading together. It is a patient helper for practice.
- It does **not read handwriting**. Answers are spoken – or typed, for dictation.
- It hears **words, not single sounds**. Speech recognition hears "mmm" and a slow "s … o … l" badly, so the child always answers with a whole word or a choice ("the first one", "as in sun"). This shapes every game.
- Its **curriculum map is our own reading** of what children of each age usually work on, on one ladder for all countries.
- It is **new** (alpha). Every game is checked by automated tests – hundreds of generated problems per game, in English and Danish – but it has not been tried in a classroom study yet, and the word lists still need a teacher's eye. We would be glad of teachers who want to try it and tell us what is wrong.

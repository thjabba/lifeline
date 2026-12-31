# Inside the mod

To install and play, see the [main page](../README.md). This is for people who want to change it.

Comments, function names and internal documents are in **Italian**, the language the mod was written in. Coding agents have no trouble with that; if you don't read Italian, one is a good guide to this code.

## What is where

| | |
|---|---|
| `Install.cmd`, `install.ps1`, `install.py` | The installer. Standard library only. |
| `cervello/` | Rio's program, in Italian: a small local HTTP service the game talks to. It needs only Python, no packages. |
| `cervello_en/` | The same in English. **Generated** by `strumenti/lingua.py`: don't edit it by hand. |
| `lingue/en/` | What the English version changes: translated strings (`codice/`), rewritten functions (`pezzi/`), and the guide (`GUIDA.md`). |
| `strumenti/` | Tools that generate the English version and the lists of voice commands. |
| `docs/` | The protocol between game and service, Rio's diary, the room format. |
| `modelli.conf` | Which model runs, and with which options. |
| `rio-data.pack`, `datapack.py` | Data derived from the game, locked with the contents of your own disc, and the code that opens it. |
| [`../project/`](../project) | The port, with the mod's changes in C++. New files are mostly in `shared/src/app/` (`rio_libera`, `rio_language`, `rooms`, `usable`, `diary`), `shared/src/speech/italian_*` and `lifeline-windows/src/platform/rio_service.cpp`. |

After installing, `<game>/rio/` is a complete, unlocked working copy. Edit it there and restart the game.

## How a sentence travels

1. The game records your voice, and the speech recognizer writes it down.
2. If it matches a command of the current spot, and really is an order rather than a question, a refusal or a story, the game runs it.
3. Otherwise the game sends it to `servizio.py`, along with the room, Rio's position, the state of the story and what has happened.
4. `domanda_ordini.py` asks the model a short closed question: which of the possible orders is this, or none?
5. If it is none, `cervello.py` asks for Rio's answer. `controlli.py` and `coerenza.py` check it for spoilers and invented things, and may ask again.
6. The game shows the answer as a subtitle. Any order in it passes one more check in `conversation.cpp` before it runs.

What Rio is told is built from her character sheet, the layers of the story reached so far (`strati.py`), what she can see from where she stands (`percezione.py`) and the diary of this save (`diario.py`).

## Trying another model

Any GGUF model that llama.cpp can run will do.

1. Put the file in `rio/intelligenza/modelli/gguf/`.
2. Add a line to `rio/intelligenza/motore/modelli.conf`: `name|file|context|options`.
3. Change the default of `--modello` in `cervello/servizio.py` and `cervello_en/servizio.py`.

Remove the `-md` and `--spec-type` options if there is no matching draft model.

A smaller model has to do three things:

- follow a system prompt of 7,000 to 10,000 tokens, and stay in character;
- answer the closed question about orders reliably. **This matters most**: a wrong "yes" makes Rio do something nobody asked for. The thresholds are in `domanda_ordini.py`;
- write short, spoken lines as JSON (the schema is in `cervello.py`).

We tried Gemma 4 12B early on. It ran in about 13 GB together with the game, but on the same early test it started 9 orders nobody had asked for, against 4 for the 31B. That makes it a natural starting point for fine-tuning.

To distill, use the current setup as the teacher: `servizio.py` can run without the game. Vary rooms, story progress and questions, and record prompts and answers.

## Adding a language

1. Read `lingue/en/GUIDA.md`.
2. Copy `strumenti/` into `<game>/rio/`, and create `lingue/xx/` next to `lingue/en/`.
3. `python strumenti/lingua.py estrai xx` writes the tables to translate, `manca xx` lists what is still missing, and `genera xx` builds `cervello_xx/` and `stanze_xx/`.
4. Add a FastConformer model for the language, and its rules for spoken orders: `spoken_en.cpp` is the example.
5. Teach the game the new language, starting from `rio_language.cpp`. For now it knows only Italian and English.

<img src="docs/rio/header.svg" alt="Talk to Rio: Lifeline (PlayStation 2, 2004), now with a local LLM" width="100%">

**Lifeline** is a 2004 PlayStation 2 game played with your voice: you are locked in a control room, and you guide Rio, a waitress on a space hotel full of monsters, by talking to her. It understood only a fixed list of phrases.

This mod lets you **talk to Rio freely**. Say anything: she answers in character, remembers what you told her and what happened in your game, and describes the room she is standing in. A language model running **on your own PC** writes her answers. No internet, no account, no cloud.

It is built on [S95Sedan's native PC port](https://github.com/S95Sedan/lifeline), which made all of this possible.



https://github.com/user-attachments/assets/581da813-05fe-43e6-b831-f23e1cd97eae



In Italian:



https://github.com/user-attachments/assets/db74d379-190f-4140-9f15-3bb4e56de0e8



## What changes

<img src="docs/rio/then-now.svg" alt="In 2004 only listed phrases worked. With this mod any sentence gets an answer." width="100%">

- **Rio answers anything.** Ask how she feels, what she sees, what she thinks of the manager. She has her own character, taken from the game.
- **She remembers.** Your name, what you talked about, the monsters you beat, the magazine she read. Memory follows your save files: a new game starts from scratch.
- **She doesn't spoil.** She only knows what has happened so far, and she won't solve the puzzles for you.
- **Modern speech recognition.** NVIDIA FastConformer replaces the 2004 recognizer, in English and Italian. It runs on the CPU.
- **Orders in your own words.** "Go to the desk" still works at once. "Have a look at that desk" works too.
- **Subtitles**, which the original game never had, in English and Italian. The whole story mode is translated into Italian.
- **The game itself is untouched.** Puzzles, fights and story are the originals. Turn off **Free Rio** and you get the original voice commands back.

| | |
|:---:|:---:|
| <img src="docs/rio/anywhere.jpg" alt="Rio by the lockers: At home. I'd take a long shower, drink a real coffee, and sleep for a week."><br>*"If you could be anywhere else right now, where would you be?"* | <img src="docs/rio/memory.jpg" alt="Marco, the cook. See? I actually listen to you, operator."><br>*"Do you remember my name and my job?"* |
| <img src="docs/rio/see.jpg" alt="There are some magazines, a blue glowing paper, and a few cups."><br>*"What do you see around you?"* | <img src="docs/rio/job.jpg" alt="This year I'm into oil painting."><br>*"What do you do when you're not working?"* |

The answers in these screenshots are real and unedited. The questions were typed in for the capture. In the English video, Rio's answers are translations of ones she gave in Italian, because it was made before the English version was finished.

## How it works

<img src="docs/rio/how-it-works.svg" alt="You speak, the recognizer writes it down, known orders run at once, everything else goes to the local language model, and the program checks the answer." width="100%">

1. **You speak.** The recognizer turns your voice into text, whatever you said.
2. **If the game knows that order, it runs at once**, in about a third of a second, with the original animation and voice line. The model is not involved.
3. **Otherwise the model decides**: is it an order in other words, or are you just talking? To answer, it gets Rio's character and past, what is in the room, what has happened in your save and what you have said to each other. It is never given puzzle solutions.
4. **The program has the last word.** A question can never move the story forward. Harmless things, like walking to a table, she just does; for anything else she asks you first.

The model is [Gemma 4 31B](https://huggingface.co/unsloth/gemma-4-31B-it-qat-GGUF), running in [llama.cpp](https://github.com/ggml-org/llama.cpp). Answers usually take 2 to 3 seconds. The first one in a new room can take up to 9.

## What you need

| | |
|---|---|
| **The game** | Your own disc image of **Lifeline, USA (SLUS-20848)**. No game is included here, and please don't ask for one. |
| **Graphics card** | **NVIDIA with 24 GB of memory**, about 22 GB of it free. Tested only on an RTX 4090. |
| **PC** | Windows 10 or 11, 64-bit, 32 GB of memory, about 30 GB of disk space |
| **Microphone** | Any |

**That graphics card is a lot, and we know it.** The next step is a distilled model that needs far less, and anyone is welcome to build it: see [Make it lighter](#make-it-lighter).

With a smaller card you can still install everything: the game, the subtitles and the new speech recognition work, but Rio won't answer freely.

## Install

Everything goes into one folder that you choose. Nothing is installed in Windows: no registry entries, no shortcuts, no services. **To remove it, delete the folder.**

1. On this page, click **Code**, then **Download ZIP**, and extract it.
2. Open the **`mod`** folder and double-click **`Install.cmd`**.
3. Pick your disc image, then an empty folder.
4. Wait. It converts your disc, then downloads about 18 GB, most of it the language model. If it stops, run it again: it picks up where it left off.
5. Start **`lifeline.exe`** in the folder you chose. Hold **T** (or **RB** on a controller) and talk.

Windows may warn you about an unknown program, because nothing here is signed. The installer is a readable script, [`mod/install.py`](mod/install.py), and it checks the fingerprint of every file it downloads.

The language is under **Options > Display > Text Language**: English or Italian. It switches subtitles, speech recognition and Rio together.

<details>
<summary><b>Let a coding agent do it for you</b></summary>

Open Claude Code, or another agent that can run commands on your PC, in an empty folder, and paste this. Replace the path with yours.

```text
Install the mod from https://github.com/thjabba/lifeline on this Windows PC.
My disc image of Lifeline (USA, SLUS-20848) is at: C:\path\to\Lifeline.iso

- Read README.md and mod/install.py first, and tell me what they will do.
- Check that I have an NVIDIA card with 24 GB of memory and 30 GB of free disk space.
- Clone the repository into this folder, then run mod/install.ps1 with
  -Iso set to my disc image and -Folder set to a new "Lifeline" folder in here.
- Don't install anything system-wide and don't download the game from anywhere.
- When it ends, run mod/install.ps1 -Game <that folder> -Check and tell me the result.
```

</details>

<details>
<summary><b>I already have S95Sedan's port installed</b></summary>

From the `mod` folder, in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Game "C:\path\to\Lifeline"
```

It needs version 1.0.2 of the port. Your saves stay where they are, and the original program is kept as `lifeline.original.exe`. To go back, delete the `rio` folder and rename it to `lifeline.exe`.

</details>

<details>
<summary><b>Build it yourself</b></summary>

Build the port as described in [its own guide](docs/PORT.md), then run `mod/install.ps1` with `-Exe` pointing to your `lifeline.exe`. More in [`mod/README.md`](mod/README.md).

</details>

## Good to know

| Key | |
|---|---|
| **T** / **RB** | Hold to talk |
| **Tab** | Shows the names of the things around Rio |
| **F8** | Writes a note in the log, handy for reporting a problem |
| **P** / **Start** | Pause; it also shows your current objective |

- **Close other heavy programs.** If the graphics card runs out of memory, Rio's answers arrive late or not at all.
- **Rio's new lines are text only.** The original voice acting is untouched, and nobody's voice was cloned.
- **Free talk works in 30 rooms**, the whole story except a few short scenes. The bonus games are as they were.
- **She gets things wrong sometimes**, like any language model.
- **English has only been tested with a synthetic American voice** so far, and a strong foreign accent can confuse it. Feedback from real speakers is very welcome.

## Make it lighter

A 24 GB card is out of reach for most people, and Rio does not need everything a general 31B model knows. A smaller model, distilled or fine-tuned on her way of talking, should run on far more PCs.

If you want to try, everything you need to start is in [`mod/`](mod/README.md): the character, the prompts, the checks on what she may do, and the switch for another model. Open an issue and tell us how it goes.

Other ideas we would love to see: more languages, AMD cards, Linux and Steam Deck (the port already runs there, this mod does not yet).

## Credits and legal

- **[S95Sedan](https://github.com/S95Sedan/lifeline)** made the native PC port this mod is built on. All the code outside `mod/` is theirs, or changes to theirs. The port has no license, and this fork doesn't give you one for it: [permission has been asked](https://github.com/S95Sedan/lifeline/issues/3).
- **[ThJabba](https://github.com/thjabba)** designed, directed and tested the mod. The code was written with AI coding agents (Claude Code).
- The code in [`mod/`](mod) is under the [MIT license](mod/LICENSE). That does not cover the data pack, which derives from the game.
- **The data pack** (`mod/rio-data.pack`) holds subtitles, voice commands and room descriptions derived from the game. It is locked, and opens only with files converted from your own disc.
- **Downloaded by the installer, under their own licenses:** Gemma 4 (Apache 2.0), llama.cpp (MIT), NVIDIA CUDA libraries (NVIDIA license), ONNX Runtime (MIT), Python (PSF), and the FastConformer models by NVIDIA for [English](https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_pc) and [Italian](https://huggingface.co/nvidia/stt_it_fastconformer_hybrid_large_pc) (CC BY 4.0), exported to ONNX by [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports).

This is a free, unofficial fan project. It is not affiliated with or endorsed by Sony Interactive Entertainment or anyone who made the game. Lifeline / Operator's Side, its characters and its artwork belong to their owners.

# VerifAI voice feedback and branding

## Using a report

Choose **Listen to report** beneath the report filename. The player defaults to the interface language. Change the player language independently to English, हिन्दी or मराठी. Changing the app language resets narration to match it. You can pause, seek, or open **Read transcript**. Playback is optional and stops when you leave the report. Playing the original media pauses narration and vice versa.

The app chooses from fifteen short explanations per language based on the recorded model statuses, cutoffs and available evidence. These cover generated portraits, tiny synthetic images, missing evidence, possible face swaps, disagreement in either direction, and standalone speech. The player stays attached to the current report. It does not read filenames aloud, send media to a speech provider, or infer which pixels or frames were edited. Embedded audio is excluded from video judgments. A flag calls for verification. It does not prove manipulation.

The original VerifAI GIF loops through 30 frames over three seconds. The dashboard intro uses the complete cycle, a zoom and a localized lens glint. **About Technology → Replay intro** replays it. **Settings → Logo animation** controls motion in this browser. The default follows the device's motion preference. A user who opts in can see the animated version even on a reduced-motion system.

## Developer notes

- static/voice-lines.js contains the scripts. static/narration.js selects a recording without changing inference.
- Each language has 15 local MP3 files under static/voice. They are synthetic voice recordings generated from fixed app text. Neither the synthesis weights nor a live voice service is required for playback.
- Optional build tool build_voice.py uses local Safetensors models, PyTorch, Transformers, NumPy and FFmpeg. Supply a directory containing eng, hin and mar subfolders with their respective checkpoint, config and tokenizer files. Run `python build_voice.py PATH_TO_MMS` from app. Review the output before release.
- Developer regression test with a current Node.js runtime supporting ES modules runs via `node test_narration.mjs`. Node is unnecessary for end users.

## Speech synthesis credits

Meta AI, Massively Multilingual Speech (MMS), Pratap and colleagues. The three model cards specify [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The project uses these assets for a noncommercial research demonstration. Review the terms and voice assets before any commercial use.

| Speech model | Revision used for local rendering |
|---|---|
| [English](https://huggingface.co/facebook/mms-tts-eng) | c71de0fe7204c83f1c10820a7d696d0b450048ba |
| [Hindi](https://huggingface.co/facebook/mms-tts-hin) | 1d83b223ec78e30b944f7d96bd117eb3d7023303 |
| [Marathi](https://huggingface.co/facebook/mms-tts-mar) | 7af4a6db1df2eb20042d24cc7c180a492df1cc13 |
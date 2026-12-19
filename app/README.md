# VerifAI | Media Forensics

[Open the local dashboard](http://127.0.0.1:8787/#dashboard) · [Firebase setup and API](FIREBASE.md)

## Start on Windows

1. If using the ZIP, extract the whole folder first. Do not run the command file from inside the archive.
2. Double-click **Start-VerifAI.cmd**. On a fresh computer, have 64-bit Python 3.13 and the Windows Python launcher installed. The first launch creates a local Python environment and downloads dependencies. Allow time for PyTorch. An existing running copy opens directly.
3. Keep the server console open during the session. If the browser does not open, visit [127.0.0.1:8787](http://127.0.0.1:8787/). Press Ctrl+C in the server console to stop it.

The included models run locally. No Node, Colab or cloud inference service is needed. The client also serves the fonts, icons and Firebase browser libraries locally. Sign-in, password reset and private cloud summaries require internet access. The application listens on this computer only. Phone-size layouts are supported in responsive views. Access from another physical device requires a separate HTTPS deployment.

## Logo and voice feedback

On the dashboard, the official logo zooms in and the lens flashes. Replay it under About Technology or enable motion under Settings. On each report, select **Listen to report** to hear an explanation in English, Hindi or Marathi. See [Voice feedback and credits](VOICE.md).

## Analyse your media

1. Select **Choose File**. Inspect the preview and fingerprint. Select **Start Analysis**. Use supported media that you have permission to process. The first speech request loads a large encoder.
2. Check **Overview**, **Visual**, **Audio & Voice** and **File details** where available. On videos, select a sampled frame to seek to it. If the browser cannot play the codec, use the sampled stills. A timestamp indicates inspection, without any assertion of manipulation at that position.
3. Choose **Download JSON** or **Print / PDF**. The print preview includes a Print / Save PDF button. Exports may include filenames and hashes. Review them before sharing. Original files and sample thumbnails are excluded.
4. For an optional cloud summary, sign in from the sidebar or Settings and tick **Save a private summary to my account** before analysis. Review saved summaries under History. Use Delete to remove one. Use Settings to clear session-only results. Signing out also clears local history.

## Limits and interpretation

- Upload one file up to 64 MiB. Images support JPG, JPEG, PNG and WebP up to 16 MP. A native 32 × 32 image uses CIFAKE. Otherwise the portrait check requires one large frontal face. It was trained for FFHQ versus StyleGAN portraits.
- Videos support MP4, MOV, AVI and WebM, 6–5,400 frames, up to 90 seconds, 9 MP and 240 fps. Six positions are sampled. At least three usable single-face frames are required. When the texture and EfficientNet models disagree the result is inconclusive.
- Speech supports WAV, FLAC, MP3 and M4A. It checks a central window of up to four seconds. M4A extraction uses at most the first 90 seconds. The model cannot identify a speaker. Embedded video audio falls outside the standalone speech benchmark and is always inconclusive.
- **Flagged** calls for review. **Below cutoff** means the check did not flag the sample. **Inconclusive** indicates conflicting or insufficient evidence. "Complete" describes processing. No score proves authenticity, origin, identity or an event. See About Technology for benchmark-specific measurements.
- A new completed analysis releases the previous preview. Prior readings stay in memory until reload, sign-out or session clearing. Saving to Firebase stores only the media type, time and per-model readings. Account data is handled separately by Firebase Authentication.

## Spoken language identification

An independent [Whisper Tiny](https://huggingface.co/openai/whisper-tiny) component estimates one language from the first 30 seconds of a readable audio stream. The bundled weights run locally via Transformers. No translation or transcript is produced. The results appear in the local report, JSON and print view. Firebase summaries omit this field. Short, quiet or ambiguous audio can return Uncertain. Music, noise and code-switching such as Hinglish can mislead the estimate. The model card is included under language/whisper-tiny.

The language estimate has no influence on deepfake inference, thresholds or model weights. A smoke test used the first five WAVs in each English (US), Hindi and Marathi [FLEURS development archive](https://huggingface.co/datasets/google/fleurs). Correct language labels were returned for 5, 3 and 2 files respectively. The remaining 5 were uncertain. This small check does not estimate general language accuracy or deepfake performance. No test audio is bundled.

## Developer verification

From this folder with the environment installed, run the offline tests and the optional live integration test. The live test requires the running server. It uses two temporary Firebase accounts and generated test images, then deletes the test records and accounts.

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_firebase_backend
.\.venv\Scripts\python.exe smoke_firebase.py --live
```

The development workspace also has private fixture tests, training files and evaluation reports outside this release. Training archives and virtual environments are excluded from the ZIP. Keep model weights and training materials private and check dataset and event conditions before redistribution or competition submission.

## Source and assets

The UI uses the 13 team-provided Stitch screens and the supplied VerifAI GIF. HTML, CSS and browser modules live under `static/`. The animated emblem is shown in the sidebar, with the full GIF in About Technology. A static frame is used when reduced motion is requested.

- [IBM Plex Sans and Mono](https://github.com/IBM/plex) via Fontsource, under the SIL Open Font License.
- [Lucide](https://lucide.dev/) icons from lucide-static 1.94.0. The SVG sprite includes the icons used by this project.
- [Firebase Web SDK](https://firebase.google.com/docs/web/alt-setup) 13.5.1. The app and Auth modules are served locally with the Auth import redirected to the local app module. License notices are in `static/vendor/`.
- Local model files include EfficientNet-B0 and Wav2Vec2 base encoders plus the project’s trained heads and texture model. The project remains a research prototype.

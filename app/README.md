<div align="center">
  <img src="static/verifai.gif" alt="VerifAI animated camera lens and wordmark" width="260">
  <h1>VerifAI · Application guide</h1>
  <p><strong>Windows setup, media analysis and report interpretation</strong></p>
  <p><a href="#start-on-windows">Start on Windows</a> · <a href="#media-limits">Media limits</a> · <a href="#read-a-report">Read a report</a> · <a href="#troubleshooting">Troubleshooting</a></p>
</div>

---

VerifAI runs a browser interface and a Python analysis service on the same computer. After installation, you can check files and listen to reports offline as a guest. Signing in and saving a private summary require internet access.

## Start on Windows

**Requirements** · 64-bit Python 3.13 with the Windows launcher. For a Git checkout, install Git LFS. The app supports CPU inference and uses CUDA when available.

| Starting point | What to do |
|---|---|
| Git checkout | From the repository root, run `git lfs pull` and then `.\app\Start-VerifAI.cmd`. |
| Full project or Windows archive | Extract the entire archive. Open the folder containing `Start-VerifAI.cmd` and double-click it. |
| Existing installation | Launch the same command file. If the service is already running, it opens the dashboard. |

The first launch creates a Python environment and installs the [pinned dependencies](requirements.txt). Allow time for PyTorch. Keep the console open while using the app. If the browser does not open automatically, visit [127.0.0.1:8787](http://127.0.0.1:8787/). Stop the service with **Ctrl+C** in its console.

> [!TIP]
> Start in **Guest session** for a demonstration. No account, cloud inference service, Node.js installation or Colab runtime is required to analyse a file.

## Analyse a file

![Three steps in VerifAI. Confirm the file, compare detection signals and share findings.](workflow.svg)

1. **Select the original.** On Dashboard or Analyse Media, choose one file or drag it onto the upload area. Use media you have permission to inspect.
2. **Confirm the preview.** Check the filename, size and media type. Expand the SHA-256 fingerprint when available. If the file is wrong, use **Replace**.
3. **Choose what to retain.** Saving is off by default. If signed in, you can opt into a private summary before starting.
4. **Start Analysis.** Keep the tab open. The first speech check may take longer while the encoder loads.
5. **Review the readings.** Check the model name, score, cutoff and coverage. Open **File details** to confirm the fingerprint and report ID.
6. **Export or clear.** Select **Download JSON** or **Print / PDF**. Use **Settings → Clear session** to remove local history and previews from the tab.

## Media limits

Upload **one file up to 64 MiB**. The file must also decode successfully and meet the limits for its media type.

| Media | Extensions | What the app checks |
|---|---|---|
| Image | JPG, JPEG, PNG, WebP | Single frame up to 16 MP. Native 32 × 32 images use CIFAKE. Other sizes require one large, front-facing face for the portrait check. |
| Video | MP4, MOV, AVI, WebM | Up to 90 seconds, 9 MP per frame, 240 fps and 6–5,400 frames. Six positions are sampled. At least three must show one usable face each. |
| Audio | MP3, WAV, FLAC, M4A | Up to four seconds from the center of the available signal. M4A uses the first 90 seconds for window selection. Very short or quiet recordings may be skipped. |

For portraits, prefer an original close-up. For video, use a clear single speaker. For audio, choose a clip with audible speech and little background noise. Resizing an arbitrary photo to 32 × 32 changes the test the app selects.

## Read a report

**Complete** describes the processing state. The verdict describes the evidence.

| Verdict | Interpretation | Suggested next step |
|---|---|---|
| **Flagged** | A supported check reached its threshold. A video flag requires agreement between both visual models. | Request the original and independently confirm the source before sharing. |
| **Below cutoff** | A supported check found insufficient evidence to raise a flag. | Check context, provenance and edits beyond the model's scope. |
| **Inconclusive** | Evidence was missing, conflicting or outside the validated task. | Review the individual signals and obtain a clearer or earlier copy. |

### Which evidence should I review?

<details>
<summary><strong>Photo · Check which model ran</strong></summary>

The portrait model compares FFHQ and StyleGAN faces. The small-image model evaluates native 32 × 32 CIFAKE images. Neither benchmark covers every kind of photo edit. Check the original file, its source and any resizing before interpreting the score.

</details>

<details>
<summary><strong>Video · Investigate conflicting readings</strong></summary>

**Visual** shows the face-swap and face-texture readings separately. A compressed clip may cross the texture cutoff while the face-swap score stays low. VerifAI preserves both readings and withholds a combined flag. Select a sampled frame to seek to it. If the browser cannot play the codec, inspect the available stills. These timestamps identify inspected frames and do not locate a proven edit.

**Audio & Voice** shows the embedded speech reading separately. The speech model was evaluated on standalone recordings. Embedded audio cannot trigger a video flag. When neither visual model flags the clip, the video can still be inconclusive because the audio remains unverified.

**Listen to this explanation** &nbsp; [English](static/voice/en/videoTexture.mp3) · [हिन्दी](static/voice/hi/videoTexture.mp3) · [मराठी](static/voice/mr/videoTexture.mp3)

</details>

<details>
<summary><strong>Voice note · Find the analysed interval</strong></summary>

Read the start and end times in the speech result. Only the selected window contributes to that score. A low reading in one window cannot rule out changes elsewhere in the recording. Verify a speaker’s identity using a separate trusted contact method.

</details>

### Listen in English, हिन्दी or मराठी

Select **Listen to report** beneath the filename. Use the player's language menu to change narration without changing the interface. Pause, seek or open **Read transcript**. The app selects one of 15 explanations per language based on the report. The 45 recordings are stored locally. No uploaded media or filename is sent to a narration service.

The transcript reproduces the **report explanation**. Whisper Tiny independently estimates one spoken language from up to the first 30 seconds of media audio. It does not transcribe or translate the uploaded conversation. Mixed speech, noise and short clips can make the estimate uncertain.

> [!WARNING]
> The interface language, spoken-language estimate and spoof detector serve different purposes. In a small external check, the detector flagged six of six genuine Hindi recordings and six of six genuine Marathi recordings. Verify a suspicious voice message through a trusted independent channel. See [external evaluation](Evaluation-Update.md).

Use **About Technology → Replay intro** to replay the official logo animation. **Settings → Logo animation** controls the opening zoom and lens effect. The default follows the device's reduced-motion preference. See [voice controls and model credits](VOICE.md).

## Privacy and retention

| Location | Stored information | How to remove it |
|---|---|---|
| Local Python service | Temporary copies of uploaded media and extracted audio | Normal request cleanup removes temporary files after processing. |
| Current tab | Previews, filenames, readings and fingerprints | A new completed analysis releases the previous preview. Refresh, sign out or clear the session to remove local results. |
| Browser preferences | Interface language and logo motion preference | Update Settings or clear site data. |
| Optional Firestore history | Media type, creation time, model names, statuses, scores and cutoffs | Open a saved summary and choose **Delete**. Clearing the tab leaves cloud summaries intact. |
| Downloaded JSON or PDF | Report details that may include filenames, scores and fingerprints | Manage the exported files on your device. |

The app excludes media, previews, filenames, hashes and language estimates from saved Firestore summaries. Account information is handled separately by Firebase Authentication. Keep the original file and an exported report if another reviewer must compare fingerprints. A matching hash establishes that the bytes match.

## Troubleshooting

| Symptom | Check |
|---|---|
| Dashboard does not open | Keep the launcher console open. Check `py -3.13 --version` and visit the [local status endpoint](http://127.0.0.1:8787/api/status). |
| Speech or language model fails after cloning | Run `git lfs pull` and `git lfs fsck` at the repository root. Run the release verifier below. |
| Sign-in is unavailable | Use guest mode or configure the local Firebase web settings using the [Firebase guide](FIREBASE.md). Keep local configuration and credentials out of Git. |
| Another analysis is running | The local service processes one analysis at a time. Wait for it to finish. |
| A report link expires after refresh | Local results live in tab memory. Reanalyse the original or open the saved summary if you opted in. |
| No voice playback | Check device audio and the player language. Use **Read transcript** and confirm `static/voice/` was extracted. |
| Video is repeatedly inconclusive | Check face coverage, model disagreement and audio scope. Repeated analysis cannot recover details lost during compression. |

## Developer verification

From the folder containing this README, after first launch, run the offline checks.

```powershell
.\.venv\Scripts\python.exe verify_release.py
.\.venv\Scripts\python.exe -m unittest -v test_firebase_backend
```

The release check verifies model integrity, the application shell, the status endpoint and a generated image request. Developers with a current Node.js runtime can run `node test_narration.mjs` to check narration selection and audio assets.

<details>
<summary><strong>Optional live Firebase integration test</strong></summary>

Use only an authorized test project with a running server. The script creates two temporary accounts, performs real database operations with generated test images, and attempts to delete the test records and accounts.

```powershell
.\.venv\Scripts\python.exe smoke_firebase.py --live
```

</details>

## Implementation and credits

- [Technical guide](VerifAI-Technical-Guide.md) · Architecture, model training, API contracts and benchmark metrics.
- [Evaluation update](Evaluation-Update.md) · Sampling, compression and multilingual checks.
- [Firebase guide](FIREBASE.md) · Optional web configuration, authentication and private history.
- [Voice and branding](VOICE.md) · Narration scripts, synthetic speech attribution and usage terms.
- The interface uses the team's Stitch designs and official VerifAI GIF, [IBM Plex](https://github.com/IBM/plex), [Lucide](https://lucide.dev/) icons and the [Firebase Web SDK](https://firebase.google.com/docs/web/alt-setup). See [bundled notices](static/vendor/) and the [Whisper model card](language/whisper-tiny/README.md).

This release is designed for local research and human review. The service binds to this computer. Public hosting and use from other devices require a separate deployment and security review.

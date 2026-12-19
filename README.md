<div align="center">
  <h1><img src="docs/intro.svg" alt="PS09 · Media forensics. Check the evidence before sharing. Image, video and speech analysis on your device." width="50%"><img src="app/static/verifai.gif" alt="VerifAI" width="50%"></h1>
  <p><img src="docs/metrics.svg" alt="5 detection models · 214,718 training items · 110,320 test items scored · 3 report languages" width="100%"></p>
  <p><strong><a href="#one-recording-two-face-swaps">Inspect a case</a> &nbsp; · &nbsp; <a href="#explore-the-video-results">Explore 180 clips</a> &nbsp; · &nbsp; <a href="#run-the-app">Run locally</a> &nbsp; · &nbsp; <a href="#benchmark-results">See the KPIs</a> &nbsp; · &nbsp; <a href="app/VerifAI-Technical-Guide.md">Technical guide</a></strong></p>
</div>

**Can you trust a video forwarded to you?** VerifAI shows which parts of a file it could check, where the models disagree and what to verify next. It runs locally on Windows and explains the findings in **English, हिन्दी and मराठी**.

## One recording, two face swaps

A video crosses the face-texture cutoff, but its face-swap score is only **0.116**. Would you raise a flag?

<details>
<summary><strong>Reveal the verdict and the true label</strong></summary>

**Inconclusive. The clip was genuine.** Texture reached 0.588, above its 0.500 cutoff. EfficientNet stayed below 0.741. VerifAI requires both visual checks to flag a video, so the reviewer can inspect the disagreement before acting.

Look at the next two rows in the chart. The same rule missed the higher-quality swap and caught the lower-quality one.

</details>

[![Original and higher-quality swap were inconclusive. The lower-quality swap crossed both thresholds and was flagged.](docs/video-comparison.svg)](VG-video/density.csv)

The white markers show the cutoffs for [EfficientNet](app/models/video/threshold.json) and [face texture](app/models/texture/threshold.json). A score measures a model signal. It cannot tell you the probability that a clip is fake. [See the three source rows](VG-video/density.csv) for `fedw0/si1084` at six positions.

**Listen to the app explain this disagreement** &nbsp; [English](app/static/voice/en/videoTexture.mp3) · [हिन्दी](app/static/voice/hi/videoTexture.mp3) · [मराठी](app/static/voice/mr/videoTexture.mp3) · [Read the transcripts](app/static/voice-lines.js)

## Explore the video results

We tested two rules on the same **60 genuine recordings and 120 face swaps** from six people. Requiring agreement avoided six false alarms but flagged **67 fewer swaps**. The difference was greatest on higher-quality swaps, where the count dropped from 56 to 12. Under the current rule, **131 of 180 results were inconclusive**.

[![Each column represents one recording. Requiring both models flags 0 originals, 12 higher-quality swaps and 37 lower-quality swaps. Using either flags 6 originals, 56 higher-quality swaps and 60 lower-quality swaps.](docs/video-outcomes.svg)](docs/VerifAI-Explorer.html)

> [!TIP]
> **[Open the interactive benchmark file](docs/VerifAI-Explorer.html)** → On GitHub, choose **Download raw file**, then open the saved HTML in your browser. It runs offline with the recorded scores. No installation or media files are needed.
>
> Select **Show a changed verdict** and switch from **6 frames** to **18 frames**. Two clips trade places under the current rule, so the total stays at 49. Try **Either flags** to see which originals trigger false alarms.

<details>
<summary><strong>Compare counts, false alarms and inconclusive results for all four settings</strong></summary>

| Sampled frames | Rule | Genuine flagged | Swaps flagged | Inconclusive |
|---:|---|---:|---:|---:|
| **6** | **Both · current app** | **0 / 60** | **49 / 120** | **131 / 180** |
| 18 | Both | 0 / 60 | 49 / 120 | 131 / 180 |
| 6 | Either | 6 / 60 | 116 / 120 | 0 / 180 |
| 18 | Either | 6 / 60 | 117 / 120 | 0 / 180 |

The current app leaves all 60 originals and 71 swaps unresolved. Embedded speech falls outside its validated audio task, so two low visual readings still leave the overall video inconclusive. The experimental rule considers visual evidence alone and returns **Below cutoff** when neither model flags a clip.

These are exploratory comparisons on the same held-out clips. They measure our own decision rules. We have no head-to-head results against commercial products.

[Review the experiment](app/Evaluation-Update.md) · [Inspect the decision code](app/static/views.js) · [Recalculate the counts](VG-video/measure.py)

</details>

## What sets VerifAI apart

| What a reviewer needs | How VerifAI helps |
|---|---|
| Understand a warning | Inspect scores, cutoffs and sampled frames. Conflicting readings stay visible even when the overall verdict is inconclusive. |
| Protect sensitive media | Work offline as a guest after setup. Optional private history saves a summary and excludes the original, filename and fingerprint. |
| Explain a result to someone else | Switch between three narration languages, follow the transcript or print a report. No repeat inference is needed. |
| Recheck the evidence | Match the file’s SHA-256 fingerprint against a JSON export. Follow the links below to inspect model metrics and reproduce the video comparison. |

## Run the app

Install **Git with Git LFS** and **64-bit Python 3.13** with the Windows launcher. Run these commands in PowerShell.

```powershell
git lfs install
git clone https://github.com/dhruvhadal/VerifAI.git
Set-Location VerifAI
git lfs pull
.\app\Start-VerifAI.cmd
```

The first launch installs dependencies and opens the [local dashboard](http://127.0.0.1:8787/). Keep the console open. CPU inference is supported. Guest mode requires no Firebase account. Use Git LFS to retrieve the two large speech and language files.

<details>
<summary><strong>Walk through a file from upload to exported report</strong></summary>

1. **Choose File** · Select a permitted close-up portrait, short single-face video or clear recording. Check the preview and SHA-256 fingerprint.
2. **Start Analysis** · Open the model readings. For video, inspect the sampled frames and compare the two signals with their cutoffs.
3. **Listen to report** · Switch the narration language without rerunning inference. Expand the transcript to follow along.
4. **Download JSON** or **Print / PDF** · Keep the report with the original file. Compare fingerprints if someone sends another copy.

</details>

[Supported formats and troubleshooting](app/README.md) · [Voice controls and credits](app/VOICE.md) · [Optional account setup](app/FIREBASE.md)

## Benchmark results

The team evaluated four tasks with five classifiers. After deduplication, the collection contained **381,085 labeled items**. Quality checks left **214,718 training items** and **110,320 scored held-out items**, counting each video once. [Dataset splits and training protocol](app/VerifAI-Technical-Guide.md)

Each row links to its recorded test metrics at the cutoff used by the app. Both video rows use the same 180 clips. **No individual percentage represents the accuracy of the whole application.**

| Model and benchmark | Scored | Accuracy | Recall | False-positive rate |
|---|---:|---:|---:|---:|
| [Portraits · FFHQ vs StyleGAN](app/models/portraits/test_metrics.json) | 20,000 | 76.37% | 57.53% | 4.80% |
| [Small images · CIFAKE](app/models/cifake/test_metrics.json) | 19,962 | 92.49% | 89.70% | 4.74% |
| [Standalone speech · ASVspoof 2019 LA](app/models/speech/test_metrics.json) | 70,178 | 94.60% | 94.44% | 4.00% |
| [Video · EfficientNet](app/models/video/test_metrics.json) | 180 | 59.44% | 40.83% | 3.33% |
| [Video · Face texture](app/models/texture/test_metrics.json) | 180 | 95.56% | 96.67% | 6.67% |

**Recall** measures the share of manipulated samples flagged. **False-positive rate** measures the share of genuine samples flagged. Accuracy is calculated on scored items. The speech model scored 70,178 of 71,237 eligible recordings.

> [!IMPORTANT]
> **Where the benchmarks stop applying**
>
> - **Images** · Accuracy fell to about 49% when the two image classifiers switched datasets. General photo edits fall outside these benchmarks.
> - **Video** · H.264 recompression reduced texture accuracy from 95.56% to 82.22%. The current rule returned Inconclusive on all ten clips in a small external check.
> - **Speech** · A small external test flagged all six genuine Hindi and all six genuine Marathi recordings. Language support for narration does not establish spoof-detection accuracy in those languages.

[External and compression tests](app/Evaluation-Update.md) · [Matched video protocol](VG-video/Video-Run.md)

## Engineering and reproducibility

<details>
<summary><strong>Explore the architecture, source code and training notebooks</strong></summary>

| Component | Implementation |
|---|---|
| [Interface](app/static/) | Responsive HTML, CSS and JavaScript modules, local language resources and offline narration |
| [Local service](app/server.py) | FastAPI and Uvicorn, upload validation, temporary file handling and report generation |
| [Detection](app/engine.py) | EfficientNet-B0 features, [texture descriptors](app/texture.py), Wav2Vec2 and task-specific classifiers |
| [Language estimate](app/spoken_language.py) | Whisper Tiny estimates the spoken language independently of the verdict |
| [Private history](app/firebase_backend.py) | Optional Firebase Authentication and user-scoped Firestore summaries with [access rules](app/firestore.rules) |
| Training | [Pilot notebooks](VG-input/) · [Data preparation](VG-scale/) · [Full experiments](VG-video/) · [Model export](app/VG_Export.ipynb) |

The team built the task-specific classifiers, sampling and decision logic, validation-based cutoff selection, evaluation pipeline and report experience on top of pretrained encoders. The [technical guide](app/VerifAI-Technical-Guide.md) documents the architecture and API.

</details>

<details>
<summary><strong>Verify the release and reproduce the decision table</strong></summary>

After the first successful launch, run the following from the repository root in a second PowerShell window.

```powershell
git lfs fsck
.\app\.venv\Scripts\python.exe VG-video\measure.py
Set-Location app
.\.venv\Scripts\python.exe verify_release.py
.\.venv\Scripts\python.exe -m unittest -v test_firebase_backend
```

The measurement script uses committed scores, so no raw videos are required. In the six-frame block, compare `live` with `either`. The first three counts are genuine clips flagged, below cutoff and inconclusive. The next three counts follow the same order for swaps.

The release check verifies model integrity and exercises local image inference. The backend tests use isolated fixtures. Retraining requires separately obtained data and the notebook environments.

</details>

## Responsible use

VerifAI is a local research prototype for human review. A flag warrants investigation. A low score cannot prove authenticity. A file hash can establish a byte match but cannot establish the truth of an event.

Only process media you have permission to inspect. Review filenames and hashes before sharing exports. Keep the service on loopback. Public deployment requires a separate security and privacy review. Source datasets, pretrained weights and [voice assets](app/VOICE.md) carry their own terms, including noncommercial restrictions.

<div align="center">
  <p><strong>VerifAI · PS09</strong> &nbsp; · &nbsp; <a href="app/README.md">Application guide</a> &nbsp; · &nbsp; <a href="app/VerifAI-Technical-Guide.md">Technical reference</a> &nbsp; · &nbsp; <a href="app/Evaluation-Update.md">Evaluation record</a> &nbsp; · &nbsp; <a href="app/static/verifai.gif">Official animation</a></p>
</div>

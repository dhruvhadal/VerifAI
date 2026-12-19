<div align="center">
  <img src="app/static/verifai.gif" alt="VerifAI animated camera lens and wordmark" width="340">
  <h1>VerifAI · Media Forensics</h1>
  <p><strong>Check a photo, video or voice recording before you share it.</strong></p>
  <p>English · हिन्दी · मराठी &nbsp; | &nbsp; Local inference &nbsp; | &nbsp; PS09 research prototype</p>
  <p><a href="#run-the-app">Run the app</a> · <a href="#one-recording-two-face-swaps">See a real result</a> · <a href="#benchmark-results">Review the KPIs</a> · <a href="app/VerifAI-Technical-Guide.md">Technical guide</a></p>
</div>

---

VerifAI helps a reviewer investigate possible synthetic media on a Windows computer. Each report shows **what the models examined, which signals crossed a threshold, and what remains uncertain**. You can inspect the evidence, listen to the explanation in three languages and export a copy for review.

## What sets VerifAI apart

| Reviewer question | What VerifAI gives you |
|---|---|
| Why did this video raise a warning? | Separate face-swap and texture scores, a cutoff for each, and timestamps for the frames the models actually inspected. |
| What if the checks disagree? | An **Inconclusive** verdict with the conflicting readings preserved. A reviewer can see exactly where the disagreement occurred. |
| Can I check sensitive media without an account? | Yes. Guest analysis runs on your computer after setup. Cloud saving is optional and excludes the original media. |
| Can someone understand the result without reading model scores? | **Listen to report** plays a plain-language explanation in English, Hindi or Marathi. The player and transcript work offline. |
| Can another reviewer check my work? | The JSON and print reports include the file fingerprint and model readings. The repository includes test results, thresholds and code for comparing decision rules. |

## One recording, two face swaps

**Why use two visual checks?** In this matched example, texture alone would have flagged all three clips, including the genuine original. Requiring agreement avoided that false alarm. It also left the higher-quality swap unresolved.

[![Matched video example. Original and higher-quality swap were inconclusive. The lower-quality swap crossed both thresholds and was flagged.](docs/video-comparison.svg)](VG-video/density.csv)

The bars show model scores, not probabilities. The white markers represent the [EfficientNet cutoff](app/models/video/threshold.json) of **0.7412** and the [texture cutoff](app/models/texture/threshold.json) of **0.5000**. To reproduce this example, open the [recorded scores](VG-video/density.csv) and filter for `fedw0/si1084` with `count = 6`.

**Hear the explanation for conflicting signals** &nbsp; [English](app/static/voice/en/videoTexture.mp3) · [हिन्दी](app/static/voice/hi/videoTexture.mp3) · [मराठी](app/static/voice/mr/videoTexture.mp3) · [Transcripts](app/static/voice-lines.js)

### The trade-off across 180 labeled clips

We compared two rules on the **same 60 genuine recordings and 120 face swaps** at six sampled positions per clip. The comparison measures our own decision rules. We have not run a head-to-head evaluation against commercial products.

| Decision rule | Genuine clips flagged | Swaps flagged | Inconclusive |
|---|---:|---:|---:|
| Flag if either visual model crosses its cutoff | 6 / 60 | 116 / 120 | 0 / 180 |
| **Current app** · Require both visual models to cross | **0 / 60** | **49 / 120** | **131 / 180** |

The current rule avoided six false alarms but flagged 67 fewer swaps. All 60 genuine clips and 71 swaps were inconclusive. The app cannot verify embedded speech, so even two low visual scores leave the overall video unresolved. A reviewer should request the original recording before drawing a conclusion.

[Review the experiment](app/Evaluation-Update.md) · [Inspect the decision code](app/static/views.js) · [Recalculate the counts](VG-video/measure.py)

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

### A short demo for judges

1. **Choose File** · Select a permitted close-up portrait, short single-face video or clear recording. Check the preview and SHA-256 fingerprint.
2. **Start Analysis** · Open the model readings. For video, inspect the sampled frames and compare the two signals with their cutoffs.
3. **Listen to report** · Switch the narration language without rerunning inference. Expand the transcript to follow along.
4. **Download JSON** or **Print / PDF** · Keep the report with the original file. Compare fingerprints if someone sends another copy.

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

| Component | Implementation |
|---|---|
| [Interface](app/static/) | Responsive HTML, CSS and JavaScript modules, local language resources and offline narration |
| [Local service](app/server.py) | FastAPI and Uvicorn, upload validation, temporary file handling and report generation |
| [Detection](app/engine.py) | EfficientNet-B0 features, [texture descriptors](app/texture.py), Wav2Vec2 and task-specific classifiers |
| [Language estimate](app/spoken_language.py) | Whisper Tiny estimates the spoken language independently of the verdict |
| [Private history](app/firebase_backend.py) | Optional Firebase Authentication and user-scoped Firestore summaries with [access rules](app/firestore.rules) |
| Training | [Pilot notebooks](VG-input/) · [Data preparation](VG-scale/) · [Full experiments](VG-video/) · [Model export](app/VG_Export.ipynb) |

The team built the task-specific classifiers, sampling and decision logic, validation-based cutoff selection, evaluation pipeline and report experience on top of pretrained encoders. The [technical guide](app/VerifAI-Technical-Guide.md) documents the architecture and API.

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
  <p><strong>VerifAI · PS09</strong> &nbsp; · &nbsp; <a href="app/README.md">Application guide</a> &nbsp; · &nbsp; <a href="app/VerifAI-Technical-Guide.md">Technical reference</a> &nbsp; · &nbsp; <a href="app/Evaluation-Update.md">Evaluation record</a></p>
</div>
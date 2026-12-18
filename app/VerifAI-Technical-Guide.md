# VerifAI | Media Forensics

**PS09 • Project overview and technical reference • Trilingual Windows release**

For the project team, reviewers and developers. Earlier research files use the working name VeriGuard. This guide describes the local VerifAI application and distinguishes its measured results from proposed improvements.

## 1. Executive overview

VerifAI helps a reviewer decide which media deserve further investigation. A user selects one file, inspects its fingerprint, runs local analysis and receives a report explaining which checks ran, their scores and their limits. The reviewer can download JSON, print a PDF or optionally save a compact private summary.

**The central design decision is to allow uncertainty.** A face swap, a synthetic portrait and spoofed speech are different tasks. A single percentage would obscure disagreements and unsupported inputs. The application preserves the separate readings and asks for manual review when evidence is inadequate.

| Project measure | Verified scope |
|---|---|
| Inputs | Still images, videos and standalone audio |
| Detection | Five classifiers covering four benchmark tasks |
| Additional analysis | Independent spoken-language estimate using Whisper Tiny |
| Data | 381,085 labeled items after image deduplication, 214,718 training items used, 110,320 scored test items counting each video once |
| Interface | English, Hindi and Marathi, with local preference storage |
| Runtime | Browser and Python service on the same computer, optional Firebase account |
| Key limitation | No validated overall application accuracy or reliable general-purpose authenticity guarantee |

**Demonstration sequence.** Start the local server, select a permitted original file and verify its name and fingerprint. Start analysis, open the individual readings, explain any exclusions, then export the report. If comparing two runs, record the input SHA-256, model hashes, cutoffs and inspected timestamps. Use the original file for both runs.

## 2. Architecture and data flow

~~~text
Browser on the user's device
  HTML + CSS + JavaScript modules
  choose file → preview → optional Web Crypto SHA-256
       │
       │ multipart POST /api/analyze
       ▼
FastAPI / Uvicorn on 127.0.0.1:8787
  origin and size checks → optional identity verification → analysis lock
  temporary file → decode → route by media type
       ├─ image → CIFAKE or portrait classifier
       ├─ video → shared face crops → EfficientNet + texture
       │          first audio stream → experimental speech reading
       └─ audio → centered window → Wav2Vec2 speech classifier
  audio/video → separate Whisper language estimate
  server fingerprint → UTC timestamp → local report
       ├─ optional private readings → Firestore via authenticated REST
       └─ browser → session history → JSON or print
~~~

**Boundary.** Local means the browser sends the file to a Python process on this computer. The neural networks run there. Firebase provides identity and optional storage. Guests can perform local analysis without signing in. The dashboard and backend share an origin. A phone-sized browser layout is supported, while the loopback address only reaches the device running the service.

| Source under app/ | Responsibility |
|---|---|
| Start-VerifAI.cmd, launch.py | Windows startup, environment and local server |
| static/index.html, style.css, upgrade.css | Application shell, responsive layout, logo and motion preferences |
| static/main.js | Routes, state, file selection, requests, account events, history and export actions |
| static/views.js | Shared controls, dashboard, filters, history and final verdict |
| static/report.js, pages.js | Staging, readings, inspection, print, settings, help and technology pages |
| static/i18n.js, locales/hi.js, locales/mr.js | English message keys, translated resources, formatting and persistence |
| static/auth.js, vendor/ | Firebase browser integration, local SDK, fonts and icons |
| server.py | HTTP middleware, upload checks, inference lock, temporary storage, errors and response |
| engine.py, texture.py | Preprocessing, inference, threshold verification and texture features |
| spoken_language.py, language/whisper-tiny/ | Independent language identification and local assets |
| firebase_backend.py, firestore.rules | Token verification, private summaries and database access policy |
| models/<task>/ | Classifier artifacts, threshold manifests and historical test metrics |
| test_firebase_backend.py, smoke_firebase.py, smoke.py | Unit, integration and developer media checks |

## 3. Web interface and user journey

The implementation uses native JavaScript modules and hash navigation. The team's 13 Stitch screen designs became shared views, tabs and error states. The supplied GIF uses CSS perspective and a light sweep. The startup overlay fades after about 1.35 seconds, with a CSS fallback after three seconds. Reduced motion bypasses the splash and uses still branding.

| Route | What the user can do |
|---|---|
| #dashboard | Choose or drop a file, inspect session counts and open filtered results |
| #analyse | Read Media Limits, inspect the selected file, replace it, choose optional saving and run the check |
| #report/{id} | Read the verdict, inspect evidence, seek sampled video frames and export JSON |
| #print/{id} | Review a light print layout and use the browser's PDF option |
| #history and #saved | Search and filter session reports or open and delete private summaries |
| #about and #pipeline | Review model scope and processing stages |
| #settings and #health | Manage account and session, test connectivity and inspect model file availability |
| #help | Read evidence preservation guidance and access reporting resources. No complaint is filed automatically |

Unknown hashes show a recovery page. Unsaved reports depend on active tab memory. Refreshing a local report can therefore show an unavailable message. Saved IDs can be resolved after authentication. The built-in demonstration upload has been removed.

**Localization.** The selector updates text, accessible labels, form placeholders and dates. A MutationObserver handles newly inserted views. Original text is retained in a WeakMap to allow reversible switching without replacing the file or player. The preference key is `verifai.locale`. The current Hindi and Marathi catalogs have 354 entries each. English is the fallback. Machine-readable JSON retains stable field names. Language choice never selects an inference model.

## 4. Media processing and model design

### 4.1 Images

Single-frame JPG/JPEG, PNG or WebP, up to 16 million pixels. Native 32 × 32 images select CIFAKE. Other sizes enter the portrait path. Resizing an arbitrary photo to force the CIFAKE route would invalidate its interpretation.

The portrait gate uses an OpenCV frontal-face cascade on a thumbnail up to 720 × 720. It requires exactly one face, an image short side of at least 96 pixels and face width of at least 35% of the thumbnail's short side. The gate tests suitability. The classifier receives the image, rather than an isolated detector box. Small faces in press photos and crowds often cause abstention.

Both classifiers use normalized 224 × 224 input and a frozen EfficientNet-B0 feature extractor. Each independently trained 1,280-to-1 linear head has 1,281 trainable parameters including bias. Sigmoid maps the output into the score range. The image runs used ten epochs and validation checkpoint selection.

### 4.2 Video

MP4, MOV, AVI and WebM are accepted subject to successful decoding. Limits are 90 seconds, 9 million pixels per frame, 240 fps and 6–5,400 frames. All uploads share the 64 MiB file limit.

1. Read frame count and frame rate through OpenCV with FFmpeg. Select six evenly spaced positions between 10% and 90% of the frame index range. If rounding repeats indices, use the entire range.
2. Decode selected frames and apply a quality-85 JPEG round trip. Keep frames with exactly one detected face. Resize each face to 128 × 128 and encode at JPEG quality 94.
3. Retain the frame index divided by fps as an approximate timestamp. Optional previews use the inspected frames. Require at least three usable crops.
4. Average 1,280 EfficientNet features across the usable crops. Apply a standardized logistic classifier to produce one clip score.
5. Independently compute texture features from grayscale and chroma channels. Three Gaussian residual scales and a Laplacian produce 12 maps. Seven statistics across two regional contrasts give 168 descriptors per face. Pool their means and standard deviations into 336 clip features.
6. For each logistic head, standardize using training means and scales, multiply by learned coefficients, add bias and apply sigmoid. Compare each score with its own cutoff. The final result depends on agreement.

This method inspects a sparse set of faces. It does not measure lip synchronization, track identities, locate every altered frame or prove which region was manipulated. A timestamp means the frame was inspected.

### 4.3 Speech

WAV, FLAC, MP3 and M4A are supported. The direct audio reader accepts 8–192 kHz and up to eight channels. FFmpeg extracts the first audio stream of M4A or video, limited to the first 90 seconds. The detector selects a central window of up to four seconds, mixes to mono and resamples to 16 kHz. It rejects non-finite values, less than one second of audio or standard deviation below 0.0001.

Accepted signals are standardized and right-padded to 64,000 samples. Frozen Wav2Vec2 Base produces hidden representations. Mean and standard deviation over valid time steps give 1,536 features. The head uses a 128-unit dense layer, ReLU, 0.3 dropout and one logit. Validation loss selected epoch 3 of 6. A short window can miss a manipulated passage elsewhere.

### 4.4 Spoken language

Whisper Tiny estimates a single language from up to the first 30 seconds at 16 kHz. The input requires at least two seconds of usable audio. The top language score must reach 0.65 and exceed the runner-up by at least 0.25. Ambiguous speech may return uncertain. Missing or failed extraction may return unavailable.

A small FLEURS development check returned correct labels for 5/5 US English, 3/5 Hindi and 2/5 Marathi recordings. The other five were uncertain. These 15 examples measure only a language-identification smoke test. Hindi and Marathi **deepfake accuracy remains unverified**. The app neither transcribes nor translates the audio.

## 5. Decisions and report interpretation

A supported reading is Flagged when its unrounded score reaches or exceeds its own threshold. Scores are model indicators, not calibrated odds. Complete means processing finished. An inconclusive check can still expose a technical score for review.

| Situation | Current application outcome |
|---|---|
| Supported image or standalone speech reaches cutoff | Flagged |
| Supported image or standalone speech below cutoff | Below cutoff |
| Insufficient usable evidence | Inconclusive or input error, depending on whether the file can be processed |
| Both visual video readings reach cutoff | Flagged, even when speech is inconclusive |
| Visual readings disagree | Both visual statuses become Inconclusive |
| Both visual readings below cutoff | Visual readings are Below cutoff. The overall video remains Inconclusive because embedded speech is excluded or absent |
| Video speech alone exceeds cutoff | Cannot trigger a Flagged video verdict |

**Important implementation consequence.** The current video path effectively yields Flagged or Inconclusive at the overall level. A reviewer must inspect the visual section to distinguish low visual readings from disagreement. This follows from the embedded speech override in engine.py and the aggregate verdict in static/views.js.

### Worked example from the investigated clip

Five of six frames were usable at 0.50, 1.33, 2.17, 3.79 and 4.62 seconds. EfficientNet scored 0.5176 against 0.7412. Texture scored 0.8059 against 0.5000. The two models disagreed. Embedded speech scored approximately 1.0000 but lies outside the standalone benchmark. **Inconclusive** was the expected result under the current rules.

Three local API runs gave identical scores with and without previews. The pre-redesign detector code with the installed weights also reproduced both visual scores. The earlier reported Flagged result could not be independently reconstructed. This verifies repeatability for one file, not its authenticity.

## 6. Datasets, training and reproducibility

| Collection and task | Train partition | Validation | Held-out | Total |
|---|---:|---:|---:|---:|
| 140k Real and Fake Faces, FFHQ versus StyleGAN | 100,000 | 20,000 | 20,000 | 140,000 |
| CIFAKE after exact deduplication | 88,831 | 9,871 | 19,962 | 118,664 |
| ASVspoof 2019 LA protocol | 25,380 | 24,844 | 71,237 | 121,461 |
| VidTIMIT originals and DeepfakeTIMIT swaps | 600 | 180 | 180 | 960 |
| **Total before signal quality exclusions** | **214,811** | **54,895** | **111,379** | **381,085** |

Five source collections are grouped into four tasks, counting the portrait package as one collection. The raw inventory contained 382,421 examples. Removing 1,336 duplicate CIFAKE entries produced the table. Speech quality checks excluded 93 training, 125 validation and 1,059 evaluation files. This leaves 214,718 training items, 54,770 validation items and 110,320 scored evaluation items. A clip variant is a labeled item. These totals do not count unique people or independent events.

The matched video collection contains 320 original clips and 320 swaps at each of two quality levels. It covers 32 identities. Six unseen people in three pairs appear in the held-out set. The primary archive yielded 5,758 crops. Training on 600 source clips with JPEG and H.264 variants generated 1,800 training rows. Re-encodes share content with their parent clips. The video classifier uses class-balanced logistic regression.

### Reproduction map

| Workspace location | Purpose |
|---|---|
| VG-input/ | Early pilots and small input archives. Pilot scores are superseded |
| VG-scale/ | Full image preparation, ASVspoof protocol verification and dataset audits |
| VG-video/F1_Images_Full_T4.ipynb | Full frozen-feature image head training |
| VG-video/F2_Speech_Full_T4.ipynb | Speech features, head selection and evaluation |
| VG-video/F3_Cross_Dataset_CPU.ipynb | Evaluate frozen image heads on the opposite dataset |
| VG-video/V1_Video_Expand_CPU.ipynb | Matched clip preparation |
| VG-video/V2_Video_Full_CPU.ipynb | Video baseline and compression experiments |
| VG-video/V3_Video_EfficientNet_T4.ipynb | Primary visual video experiment |
| app/VG_Export.ipynb, import_models.py, verify.py | Export, import and local parity checks |

Use the workspace notebooks with their expected Drive paths and permitted source archives. Run preparation before training. Keep source recordings, identities and transformed variants in their assigned partitions. Choose checkpoints and cutoffs on validation data, freeze artifacts and evaluate the held-out set. Retain hashes, split manifests and test metrics together. Full training archives are outside the Windows distribution. The delivery package is sufficient for inference. Granting access to every dataset proposed during planning was never required for these reported runs.

## 7. Performance and error analysis

The tables below are generated from the five shipped `models/<task>/test_metrics.json` files. The locked threshold in each file was checked against its model manifest. Percentages use scored items as the denominator for accuracy. Both video rows use the same 180 clips.

| Classifier | Scored | Cutoff | Accuracy | Precision | Recall | FPR | F1 | ROC AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Portraits | 20,000 | 0.778016 | 76.37% | 92.30% | 57.53% | 4.80% | 70.88% | 0.9091 |
| CIFAKE | 19,962 | 0.625900 | 92.49% | 94.96% | 89.70% | 4.74% | 92.26% | 0.9803 |
| Video EfficientNet | 180 | 0.741213 | 59.44% | 96.08% | 40.83% | 3.33% | 57.31% | 0.9300 |
| Video texture | 180 | 0.500000 | 95.56% | 96.67% | 96.67% | 6.67% | 96.67% | 0.9826 |
| Speech | 70,178 | 0.500000 | 94.60% | 99.51% | 94.44% | 4.00% | 96.91% | 0.9903 |

| Classifier | TN | FP | FN | TP | Accuracy at 0.50 |
|---|---:|---:|---:|---:|---:|
| Portraits | 9,520 | 480 | 4,247 | 5,753 | 82.66% |
| CIFAKE | 9,526 | 474 | 1,026 | 8,936 | 92.88% |
| Video EfficientNet | 58 | 2 | 71 | 49 | 74.44% |
| Video texture | 56 | 4 | 4 | 116 | 95.56% |
| Speech | 7,060 | 294 | 3,493 | 59,331 | 94.60% |

**Reading the metrics.** TP means a manipulated item was flagged, FP means a genuine item was flagged, TN means genuine and below threshold, FN means manipulated and missed. Accuracy is (TP + TN) / scored. Precision is TP / (TP + FP). Recall is TP / (TP + FN). False-positive rate is FP / (TN + FP). F1 is the harmonic mean of precision and recall. ROC AUC measures ranking across thresholds. Coverage is scored / eligible. Speech coverage was 98.51%. Other benchmark files show complete scoring on their prepared test sets. Real uploads may have lower coverage.

**Threshold selection.** The validation procedure targeted at most 5% false positives, starting at 0.5 and raising the cutoff where necessary. The target is not guaranteed on unseen files. For primary video, raising the threshold reduced false alarms from five to two and increased misses from 41 to 71. Reporting only precision would hide the lower recall.

### Stress tests

| Frozen evaluation | Accuracy | What changed |
|---|---:|---|
| Portrait classifier on CIFAKE | 49.75% | Recall fell to 3.60% |
| CIFAKE classifier on portraits | 49.15% | False positives reached 39.07% |
| EfficientNet video with JPEG quality 45 | 57.78% | 4 of 60 genuine clips flagged |
| EfficientNet video with H.264 | 60.00% | 5 of 60 genuine clips flagged |
| Texture with JPEG quality 45 | 72.78% | 22 of 60 genuine clips flagged |
| Texture with H.264 | 82.22% | 29 of 60 genuine clips flagged |

Compression is a major confounder. The strong texture result on the matched benchmark cannot be generalized to social media. The three codec conditions reuse the same clips. The aggregate video decision needs a paired evaluation with abstention counts. Separate confusion matrices cannot determine how often the two classifiers agree on individual files.

## 8. API and middleware

Base URL `http://127.0.0.1:8787`. Accounts use a Firebase ID token in the Authorization Bearer header. Keep tokens out of screenshots and logs.

| Method and endpoint | Authentication | Contract |
|---|---|---|
| GET / | Public local | Application shell |
| GET /api/status | Public local | Device, model file availability, busy flag and maxBytes |
| GET /api/client-config | Public local | Firebase browser configuration |
| POST /api/analyze | Guest by default | Multipart field file. Optional frames=true for video previews. save=true requires sign-in |
| GET /api/me | Required | Verified user ID |
| GET /api/history | Required | Newest first. Default limit 20, range 1–50. Send nextCursor as cursor |
| GET /api/history/{id} | Required | One private summary |
| DELETE /api/history/{id} | Required | Remove one summary, HTTP 204 on success |

**Request lifecycle.** The middleware checks the Origin of writes when supplied and requires numeric POST Content-Length within the file limit plus 65,536 bytes of overhead. The service uses a nonblocking process-local lock. A second simultaneous analysis receives 409. A temporary file is written in 1 MiB chunks and checked against 67,108,864 bytes. Decoder validation follows extension routing. The server compares an optional X-Content-SHA256 with its computed digest. Temporary-directory cleanup runs when the analysis scope exits.

**Response.** The core fields are sha256, device, results, sampled_seconds and analysedAt. A reading carries model, score, threshold, status and detail. Optional fields include window_seconds on speech readings, framePreviews, language and history. The browser adds local file metadata and derives the aggregate assessment. JSON export omits preview URLs and embedded frame images. Print uses a light audit layout.

| HTTP status | Interpretation and recovery |
|---|---|
| 401 / 403 | Refresh sign-in or verify account permissions and request origin |
| 409 | Wait for the active scan |
| 413 | Check file size and multipart request length |
| 415 | Select a supported file type |
| 422 | Inspect format, decoding, fingerprint or integrity message |
| 503 | Check optional account or history service availability |

## 9. Firebase, privacy and retention

The project configuration identifies Firestore Standard in Mumbai, asia-south1. Firebase Authentication handles email/password sign-in, registration and reset. The backend verifies ID tokens and sends requests to Firestore under the authenticated user identity. Firestore rules provide a separate access boundary. Local file analysis is independent of database availability.

| Storage | Contents | Lifetime |
|---|---|---|
| Browser memory | File preview, full readings, filename, fingerprint, optional thumbnails | Prior preview released on the next completed analysis. Session reports clear on refresh, sign-out or session clear |
| Browser localStorage | Interface preference | Until changed or cleared |
| Local temporary directory | Uploaded bytes and temporary extraction files | Normal request scope |
| Firestore users/{uid}/analyses/{id} | kind, createdAt, results with model, status, score and threshold | Opt-in, retained until deleted |
| User downloads | JSON or PDF may contain filenames, hashes and readings | Managed by the user |

A confirmed save returns saved=true and an ID. A denied write can return false. A timeout may return null because the write could have succeeded. Refresh saved history before retrying. Saved summaries omit raw media, filenames, fingerprint, language estimate, frame previews and detailed timestamps. They cannot reconstruct the original file.

SHA-256 can compare byte identity. It cannot establish the recording source or prove that an event occurred. Keep original files separately if later independent review is needed. The local service sets no-store and a content security policy. The local architecture has no public hosting configuration, durable job queue or production scaling guarantee.

## 10. Setup, testing and maintenance

Extract the full Windows archive and install 64-bit Python 3.13 with the Windows launcher. Double-click Start-VerifAI.cmd. First setup downloads dependencies. Keep the server console open. The current workspace can also be started from PowerShell.

~~~powershell
Set-Location 'E:\VERIF.AI\app'
.\Start-VerifAI.cmd
~~~

Run the following in a second PowerShell window. Replace the example path with a permitted local file. The request below performs guest analysis without cloud saving.

~~~powershell
Set-Location 'E:\VERIF.AI\app'
Invoke-RestMethod 'http://127.0.0.1:8787/api/status'
.\.venv\Scripts\python.exe -m unittest -v test_firebase_backend
curl.exe -F "file=@C:\Media\clip.mp4" "http://127.0.0.1:8787/api/analyze?frames=true"
~~~

The runtime chooses CUDA when available and otherwise uses CPU. Torch uses four CPU threads and OpenCV uses two. The first audio request can take longer while encoders load. A healthy status endpoint reports file presence. The engine additionally verifies SHA-256 digests listed in threshold.json during scoring. Restore matching artifacts if this check fails.

**Verification record.** The local status endpoint reported CPU, all five model entries available and a 64 MiB limit. All 11 backend unit tests passed during documentation review. The test client emitted an httpx deprecation warning. Earlier UI checks covered mobile through desktop, locale persistence, report navigation and form validation. The prior video replay is documented in section 5. Full retraining, fresh live Firebase writes and general accuracy testing were outside this documentation pass.

For developer regression testing, smoke.py needs the local fixture archives. smoke_firebase.py --live creates temporary accounts and performs real writes and cleanup. Run it only in an authorized test environment. Review FIREBASE.md for configuration and rules. Do not include administrator credentials in a release.

### Runtime dependency pins

~~~text
torch==2.9.1
torchvision==0.24.1
transformers==4.57.6
uvicorn==0.58.0
fastapi==0.168.3
python-multipart==0.0.37
numpy==2.5.5
scipy==1.18.1
Pillow==13.0.0
soundfile==0.14.0
imageio-ffmpeg==0.8.2
opencv-python-headless==4.14.0.94
safetensors==0.8.0
PyJWT[crypto]==2.15.1
requests==2.34.2
httpx==0.28.1
~~~

Torch and Torchvision run vision and speech networks. Transformers loads Wav2Vec2 and Whisper. OpenCV, Pillow, SoundFile, SciPy, NumPy and FFmpeg handle media. Safetensors and NPZ hold model parameters. FastAPI, Uvicorn and multipart provide the HTTP service. PyJWT and Requests support authentication and REST calls. HTTPX supports testing. Browser assets include Firebase Web SDK 13.5.1, IBM Plex and Lucide. Training notebooks have separate dependencies including scikit-learn for logistic regression.

## 11. Team handoff and judging notes

| Suggested owner | Responsibility | Evidence to bring |
|---|---|---|
| Vision | Portraits, CIFAKE, face crops, texture and compression | Error counts, cutoff manifests, original and recompressed pairs |
| Speech and evaluation | ASVspoof, language identification and abstention | Protocol splits, coverage and unsupported audio examples |
| Backend and data | FastAPI, middleware, authentication and Firestore | Test results, access rules, opt-in data fields and deletion behavior |
| Interface and demo | Responsive routes, translation and exports | Live file workflow, readable report, language switch and recovery cases |

**What did the team build?** The task-specific heads, feature pipeline, matched video experiments, validation-based thresholds, decision logic, integration and reporting workflow. EfficientNet, Wav2Vec2 and Whisper are pretrained dependencies. Keep attribution and dataset permissions with the submission. The earlier reference repository list alone does not establish reuse or originality.

**Can a low score certify authenticity?** No. It describes the configured check and sample only. Seek the original recording and independent corroboration.

**Why can a visibly altered clip be missed?** Six frames can miss short edits. Faces can be small or occluded. Recompression changes texture. New generators may differ from training examples. The primary video classifier missed 71 of 120 manipulated clips at the locked threshold.

**What should be improved first?** Freeze a paired, identity-separated test set with real phone footage and new manipulation methods. Measure both-model agreement, disagreement, unavailable results, false alarms and misses by codec. Compare six-frame sampling with denser alternatives on validation data. Evaluate multilingual standalone and embedded speech separately. Keep a fresh test set untouched until the policy is frozen.

**Outside the current release.** Heatmaps, temporal forgery localization, speaker identification, verified lip-sync analysis, C2PA signature validation and automated complaint filing are outside the implemented pipeline.

## 12. Evidence index

- app/models/{portraits,cifake,video,texture,speech}/test_metrics.json and threshold.json provide benchmark counts, cutoffs and model integrity references.
- VG-video/VeriGuard-Judges-FAQ.md records inventory, training, cross-dataset results and compression tests. VG-video/Video-Run.md describes the video work.
- app/README.md, FIREBASE.md, UI-UPDATE.md and firestore.rules record setup, language checks, account behavior and deployment assumptions.
- app/engine.py, texture.py, spoken_language.py, server.py, firebase_backend.py and static/ are authoritative for the local application behavior. Historical metrics describe the evaluated datasets only.
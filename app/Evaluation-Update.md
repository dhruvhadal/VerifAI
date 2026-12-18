# VerifAI | Sampling and robustness experiments

## Release decision

Keep existing six-frame production settings and all deployed weights. The updated report exposes both visual signals, explains disagreement, and warns about speech reliability. Print includes the same explanations. JSON exports add visualSignals. A signal describes a comparison with a cutoff. It is separate from the overall assessment.

## Phase 1 • Matched test

On 180 held-out matched VidTIMIT and DeepfakeTIMIT clips, the application-style single-face gate retained 1,079/1,080 frames at six positions and 3,228/3,240 at eighteen. Both runs sampled uniformly from 10% through 90%, requiring at least half of positions usable. No model fitting or cutoff changes occurred here. The clips come from six held-out identities and share source recordings. The rules below are exploratory comparisons on a previously examined test set.

| Positions and rule | Genuine flagged / 60 | Swaps flagged / 120 | Swaps below cutoff | Inconclusive / 180 |
|---|---:|---:|---:|---:|
| 6 current overall | 0 | 49 | 0 | 131 (72.8%) |
| 18 current overall | 0 | 49 | 0 | 131 (72.8%) |
| 6 visual agreement | 0 | 49 | 4 | 73 (40.6%) |
| 18 visual agreement | 0 | 49 | 3 | 74 (41.1%) |
| 6 either signal | 6 | 116 | 4 | 0 |
| 18 either signal | 6 | 117 | 3 | 0 |
| 6 EfficientNet alone | 2 | 49 | 71 | 0 |
| 6 texture alone | 4 | 116 | 4 | 0 |

Current overall logic excludes embedded speech and treats unavailable or inconclusive speech as a reason to abstain when visual signals do not both reach cutoff. All 60 genuine clips therefore received Inconclusive. Zero false flags does not mean 60 correct authentications. Visual agreement separately allows both visual signals below cutoff, with six genuine clips still unresolved. The either-signal rule falsely flagged 10% of genuine clips. Two individual clips changed flag status with denser sampling despite equal totals.

**Local forwarded video.** The previously investigated file had 5/6 usable faces and scores of 0.5176 and 0.8059. With 13/18 usable faces these became 0.6445 and 0.1796. Texture switched sides of its cutoff. Neither run established truth. There is no ground-truth label for this file.

## Phase 2 • Compression training

A private candidate used the same 336 texture features and a balanced logistic regression with C=0.01. It trained on 600 source clips plus their H.264 CRF 27 versions. The cutoff 0.742764 was selected using the stricter of the two validation negative-score limits with a 0.5 floor. No test labels were used for fitting. These are texture-only results using the archived preprocessing.

| Condition | Production texture FP / 60 | Candidate FP / 60 | Production TP / 120 | Candidate TP / 120 |
|---|---:|---:|---:|---:|
| Matched | 4 | 1 | 116 | 90 |
| H.264 | 29 | 19 | 117 | 99 |

The H.264 false-alarm rate fell from 48.3% to 31.7% but recall also fell. H.264 is a stress test. It does not reproduce a verified WhatsApp pipeline. Do not promote this candidate.

## External video and speech checks

The ten public [UniDataPro examples](https://huggingface.co/datasets/UniDataPro/deepfake-videos-dataset) were outside the local matched training collection. Folder names supplied assumed labels. The current rule abstained on all ten, including all five swaps. The either-signal rule flagged only two swaps and three of five source clips. One swap had insufficient face coverage. This convenience sample is too small for deployment estimates.

The test used six human recordings per language from [Google FLEURS](https://huggingface.co/datasets/google/fleurs) test archives and six per language and class from [MLAAD Tiny](https://huggingface.co/datasets/mueller91/MLAAD-tiny). Each was also encoded as AAC at 64 kbps in an MP4 with a blank video track and re-extracted. Counts show raw scores reaching 0.5. Embedded scores remain excluded in production.

| Source | Standalone above cutoff | Embedded above cutoff |
|---|---:|---:|
| FLEURS Hindi human | 6/6 | 6/6 |
| FLEURS Marathi human | 6/6 | 6/6 |
| FLEURS English human | 3/6 | 3/6 |
| MLAAD English human | 4/6 | 3/6 |
| MLAAD English synthetic | 5/6 | 5/6 |
| MLAAD German human | 6/6 | 6/6 |
| MLAAD German synthetic | 5/6 | 5/6 |

These human false alarms are serious. Language, recording conditions and corpus differences are confounded. Genuine-only Hindi and Marathi checks cannot estimate sensitivity to cloned voices. Controlled remuxing does not validate speech over music or mixed speakers.

**Newer voice generators.** An isolated 1,536-feature linear head trained for 30 AdamW steps on 80 English/German MLAAD Tiny examples, including OuteTTS and Kani-TTS. A separate 24-file trial reduced false flags from 8/12 to 1/12 but caught 5/12 synthetic files versus 7/12 previously. Filenames were separated, with no guarantee of speaker or generator independence. No deployment.

## Reproduction and next evidence

From the development workspace, run the following with the original private archives present. Results are written to VG-video. External checks download public samples temporarily. Keep candidate weights and research data private.

~~~powershell
Set-Location E:\VERIF.AI\app
.\.venv\Scripts\python.exe evaluate_density.py
.\.venv\Scripts\python.exe external_audit.py
.\.venv\Scripts\python.exe train_speech_candidate.py
Set-Location ..\VG-video
.\.venv\Scripts\python.exe train_codec_candidate.py
..\app\.venv\Scripts\python.exe measure.py
~~~

The first six counts per rule in measure.py mean genuine flagged, genuine below, genuine unresolved, swap flagged, swap below and swap unresolved. Raw records are density.csv, external.csv and speech_trial.csv. Experimental artifacts are candidate_texture.npz and candidate_speech.npz. Neither replaces a deployment artifact.

Remaining work requires paired original and actual WhatsApp-forwarded clips, independently labeled modern video manipulations, native mixed audio, and both human and synthetic Hindi/Marathi examples. The official [MAVOS-DD collection](https://huggingface.co/datasets/unibuc-cs/MAVOS-DD) requires access approval. It was not used here. Hold out identities, source clips and generators before any further selection. Report coverage and false flags separately.
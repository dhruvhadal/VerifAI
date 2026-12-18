# VeriGuard · video evaluation protocol

## What changed

The earlier zip held the same sentence from 14 people. Every original had one swap. Only 12 of the 28 files belonged to training. The expanded run matches a person and sentence across the original frame sequence, the high-quality swap and the low-quality swap. Count a source recording once when describing independent material. The 28 pilot examples overlap this collection.

The expected manifest has 320 underlying recordings from 32 people. A reference to 960 clips means 320 originals and 640 manipulated versions. Do not add individual frames or repeated encodings to that total.

| Partition | People | Swap pairs | Originals | Higher quality swaps | Lower quality swaps | Total clips |
|---|---:|---:|---:|---:|---:|---:|
| Train | 20 | 10 | 200 | 200 | 200 | 600 |
| Validation | 6 | 3 | 60 | 60 | 60 | 180 |
| Test | 6 | 3 | 60 | 60 | 60 | 180 |

A pair always belongs to one partition. Pilot assignments stay fixed. The other nine pairs are shuffled with seed 902. Only three independent pairs contribute to the test result. One false alarm changes the test false-positive rate by 1.67 percentage points if all 60 genuine clips are scored.

## Reproduce the saved run

1. Check the results folder first. Read `config.json`, `threshold.json`, `test_metrics.json`, `test_by_quality.json`, `test_jpeg45_metrics.json` and `test_h264_metrics.json`. A saved run needs no further training.
2. The private inputs to `V2_Video_Full_CPU.ipynb` are `Matched_Video_v2.zip` and `Matched_Video_H264.zip` under `VG_lab/input/TIMIT_v2`. The second is a transformed copy of the same recordings. The notebook runs on CPU and reads existing reports when present. Change the destination to a new experiment folder only for an independent replication. Keep the original results.
3. Skip the pilot and V1 when using the prepared inputs. V1 only inventories source archives. Zenodo refused the Colab download during preparation. The local preparation scripts supplied the matched inputs.
4. Local reproduction uses Python, NumPy, pandas, scikit-learn, requests, tqdm, OpenCV and imageio-ffmpeg. From VG-video, run `python local_prep.py`, `python video_frames.py`, `python codec_test.py` and `python run_local.py`. The notebook generator reads the earlier pilot notice. Source downloads use publisher MD5 values. Retain the two notices and the original source credits.

## Model and measurement

Six positions from 10% through 90% of each clip are sampled. Each frame passes through JPEG quality 85. The largest frontal face found by OpenCV's Haar detector at scale 1.1 with five neighbors and a 64-pixel minimum is resized to 128 × 128 and saved at JPEG quality 94. A clip with fewer than three faces across its samples is skipped. Coverage records how many clips could be scored. There is no audio or identity recognition in this experiment.

The CPU model uses relative texture measurements in three face regions, in luminance and two chroma channels. It compares Gaussian high-pass and Laplacian responses. Temporal means and standard deviations yield 336 features per clip. Training includes a JPEG-65 copy and an H.264 CRF-27 version. Feature standardization is learned only from the training partition. Class-balanced logistic regression selects its regularization strength by validation log loss from 0.0001, 0.001, 0.01, 0.1 and 1. This independently trained baseline differs from the EfficientNet pilot. The two scores cannot establish that one architecture is better.

The cutoff starts at 0.50. If too many genuine validation clips are flagged, raise it just enough for at most 5% empirical false positives, conservatively handling ties. Save the resulting cutoff and model fingerprints before scoring test clips. A low alarm rate is only useful alongside recall, coverage and the absolute confusion counts. The false-positive target does not guarantee a production rate.

The same test clips are evaluated on the primary inputs, JPEG quality 45 crops and H.264 CRF-27 transcodes. These are paired stress tests. Originals came from JPEG sequences and swaps from compressed video. A model may exploit that difference even after preprocessing. Do not present its performance as general evidence about modern deepfakes, arbitrary scenes, lip sync or audio. Obtain an independently sourced, consented collection for stronger validation. Keep that collection outside fitting and cutoff selection.

## Attribution and handling

[VidTIMIT](https://conradsanderson.id.au/vidtimit/) © Conrad Sanderson. Retain the original notice. Cite C. Sanderson and B. C. Lovell, *Multi-Region Probabilistic Histograms for Robust and Scalable Identity Inference*, 2009.

[DeepfakeTIMIT](https://zenodo.org/records/4068245) by P. Korshunov and S. Marcel. Cite *DeepFakes: a New Threat to Face Recognition? Assessment and Detection*, 2018. The source is CC BY-NC-ND 4.0. Keep derivatives private. Use permitted demo media for public presentations.

Treat the preparation files as research material. The event rulebook's build-window requirement still applies. Confirm with organizers whether trained checkpoints may be brought into the event before including them in a submission.


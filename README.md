# VerifAI • Media Forensics

A local research application for checking images, video faces and speech. It presents model signals, coverage, thresholds and uncertainty. Use the original media and corroborating evidence before relying on a finding.

## Run on Windows

Install 64-bit Python 3.13 with the Windows launcher and Git with Git LFS. In PowerShell run

~~~powershell
git lfs install
git clone https://github.com/dhruvhadal/VerifAI.git
Set-Location VerifAI
git lfs pull
.\app\Start-VerifAI.cmd
~~~

The first launch installs the Python requirements. Keep the console open and use [the local dashboard](http://127.0.0.1:8787/). Use a Git LFS checkout so the large audio weights are present. If starting from the full offline project archive, extract it and run app/Start-VerifAI.cmd directly. Internet is required for dependency installation.

## Deployment scope

This is a Python service serving its own frontend. GitHub Pages cannot execute the inference API. Keep the server bound to loopback. Public hosting would require a Python compute host, upload protection, TLS and a review of the local-only middleware and privacy language.

Guest analysis works without Firebase. To use the existing team's optional private history, obtain the web client settings from the project administrator and put them in app/firebase.web.local.json as described in [Firebase setup](app/FIREBASE.md). Never commit credentials. Model training archives, user uploads, virtual environments, private configs and experimental checkpoints are excluded.

## Project map

- [Usage and data handling](app/README.md)
- [Full technical guide](app/VerifAI-Technical-Guide.md)
- [Sampling, compression and external evaluation](app/Evaluation-Update.md)
- [Video research protocol](VG-video/Video-Run.md)
- [Pilot notebooks](VG-input), [data preparation](VG-scale) and [training and evaluation](VG-video)

The five deployed detectors are benchmark-specific. Video models can disagree, and genuine Hindi and Marathi speech triggered false positives in small external checks. The app keeps the original trained weights. Additional speech and compression experiments are separate. The research scripts require their own datasets, permissions and dependencies. Model and dataset rights remain subject to their respective terms.

## Check an installed environment

~~~powershell
Set-Location app
.\.venv\Scripts\python.exe verify_release.py
.\.venv\Scripts\python.exe -m unittest test_firebase_backend
~~~
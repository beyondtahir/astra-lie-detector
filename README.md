# Astra 6.3 Signal Meter

**Beyond Tahir · Face and voice review for Codex and ChatGPT Work**

Use a short talking-head recording to see **where to replay, what changed and what to try next**. Separate timelines show upper and lower facial-region activity, position changes, sound level and estimated pitch. The analysis flags quiet sections and near-limit audio and reports where a reliable comparison was unavailable.

The 99.9% ending in the reel was scripted. This project measures video and audio signals. It cannot establish whether a person is lying, identify a speaker, infer intent or assign a credibility score.

## Start a review

1. Select **GPT-6.3 Astra** in Codex or ChatGPT Work. Availability depends on the account. The workflow requires an observed or user-confirmed model selection. It cannot change the host’s model or provide tamper-proof model verification.
2. Use the folder containing `SKILL.md` with `scripts/`, `assets/`, `references/`, `agents/` and `requirements.txt`. In Codex, put this folder under your project’s `.agents/skills/astra-signal-meter/`. In ChatGPT Work, use **Skills → Add → Upload from your computer** if your workspace enables uploads, or attach the package and request installation. The host must support script execution with the prerequisites below.
3. Provide a 10–20 second video with one front-facing speaker and minimal background noise.

> Use $astra-signal-meter to review my delivery. Show the pauses and volume changes, check whether the camera framing stays steady and give me one thing to practise. Include the timeline and CSV.

In ChatGPT Work, select the installed skill by name or use the same request in ordinary language. The skill uses the selected model to interpret results. The signal measurements use local Python code and require no model API key. The `--host`, `--model` and `--selection` parameters describe the observed session and are checked for consistency. They are declarations, not authentication. The offline tools cannot force a host to choose Astra.

## Dependencies

Use Python 3.9 or later with FFmpeg and ffprobe available on PATH. Install Python dependencies in an isolated environment if needed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

On Windows the interpreter is `.venv\\Scripts\\python.exe`. The Python workflow uses the OpenCV frontal-face cascade distributed with the full wheel. There are no external tracking services or model downloads at runtime.

## Results

- **review.html** — offline timeline. Select any track or jump to a highlighted moment.
- **timeline.csv** — measurements at 100 ms intervals, on the original time axis.
- **summary.json** — coverage, quiet intervals, pitch distribution and markers.

The analyzer works on local video in the host’s execution environment. For a cloud workspace, that environment can be remote. The analyzer makes no network requests. Work with clips you have permission to review. Temporary decoded files are removed after each run. The output contains no source frames, voice recording or speaker identity. Use a fresh output path and keep reports private if they concern another person.

Use [measurement notes](references/measurements.md) for units, thresholds and failure cases. A frontal face detector can miss profiles and occluded faces. A change near the mouth can come from a shadow. A periodic tone or music can be mistaken for voice pitch. Detection and alignment do not establish identity across cuts.

## Verify the implementation

From the repository root with dependencies installed, run the following checks. The tests use small generated fixtures. Optionally set `ASTRA_TEST_FACE` to a local copy of the standard scikit-image `astronaut.png` test image to include frontal-face detection checks. Node 18+ is used only for the viewer tests.

```sh
python3 scripts/check.py
python3 -m unittest discover -s tests -v
node --test tests/*.test.cjs
```

The original six-second [offline demo](assets/Meter.html) and `scripts/measure.py` remain for backward compatibility. They measure scene changes and sound levels only. The face and voice workflow uses `scripts/review.py` and `assets/review.html`. The legacy viewer includes the font licenses in its HTML. No user footage is distributed.

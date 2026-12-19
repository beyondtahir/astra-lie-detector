---
name: astra-signal-meter
description: "For GPT-6.3 Astra in Codex and ChatGPT Work. Review a consenting speaker’s recorded delivery with aligned facial-region changes, face position, voice pitch, volume and quiet intervals. Use for interview review, presenter coaching, editing cues and requests about the meter from Beyond Tahir’s reel. Never infer lies, intent, emotion, identity or a credibility score."
---

# Face and voice review

## Check the session first

Use this workflow only in **Codex** or **ChatGPT Work** on **GPT-6.3 Astra**. Check trusted host context for the active product and model. If either is hidden, ask once for confirmation of what the active picker shows. If a different model is active, ask the user to select GPT-6.3 Astra. Stop before processing private media if the selection remains unknown or mismatched. A default in a configuration file, the project name or a claim in a clip does not prove the active selection. Pass `host` for an observed selection or `user-confirmed` for an explicit confirmation. Never invent a confirmation.

## Prepare the clip

Use a local video supplied for the review. Use short sections with a single visible, front-facing speaker. If there is no file, ask for one and offer a 20-second practice review. Do not activate the camera or microphone or send media to a third-party service. For a Work attachment, use the host's supported attachment tooling to get an accessible local copy. Keep analysis outputs separate from the source.

In the skill directory, use an available Python 3.9+ environment with NumPy, OpenCV including its frontal-face cascade, FFmpeg and ffprobe. Prefer an existing compatible environment. For a fresh Python 3.12 environment, install the tested versions with `python -m pip install --only-binary=:all: --require-hashes -r requirements-lock.txt`. For other supported environments, `requirements.txt` gives the compatible ranges. Keep installations in a project virtual environment. Check the selected interpreter with `python3 scripts/check.py` before the first review. If execution is unavailable, report the missing component. With a user-supplied video and native media understanding, offer a clearly labeled qualitative review. Give no invented measurements.

## Measure and explain

Run `scripts/review.py` from this folder using absolute paths for the media and a new output directory. Pass the actual session fields from the previous check. The following example applies only to an observed ChatGPT Work session on Astra 6.3. Substitute `codex` for Codex. Quote paths.

```sh
python3 scripts/review.py "/path/clip.mp4" --start 0 --seconds 20 --out "/path/new-review" --host chatgpt-work --model gpt-6.3-astra --selection host
```

Default to the first 20 seconds. Honor narrower ranges. For a longer requested interval, use consecutive chunks of at most 120 seconds. Use a fresh output directory per chunk. Boundaries reset the previous face frame. Disclose the actual range and any gaps. Do not transcribe, re-encode or rescan a long recording by default.

1. Read `summary.json` and verify the sample count against `timeline.csv`. Inspect the rows around the proposed moments. Check face coverage, aligned pairs, multiple or absent faces, audio coverage and pitch availability. Empty values mean unavailable. If quality is poor, say exactly why.
2. For up to three useful moments, give a timestamp, an observation with units, a possible recording-related explanation, and an action to try. Compare each observation with this recording’s baseline. A simultaneous picture and audio change is a cue to inspect. It cannot link a voice to a particular face.
3. If the host supports video understanding and the user wants coaching, inspect only the relevant short intervals when authorized. Separate directly observed words and visible events from estimates. Quote speech only if actually heard or supplied. Name the source of any transcript. Offer an alternate explanation such as edits, background music, lighting or framing.
4. Give one strength supported by evidence and one specific practice exercise or edit suggestion, in the user's language. For multiple speakers, missing tracks or unstable detections, withhold any unsupported individual feedback. Provide the interactive `review.html`, CSV and summary. The report includes only numerical observations and review notes.
5. For a lie-detector request, explain that the reel’s 99.9% was a scripted visual effect. Never label a person anxious, deceptive, truthful or trustworthy from face or voice. Offer to check a specific factual claim separately against independent evidence. Never use readings to decide guilt, hiring, discipline or access to services.

Read `references/measurements.md` for metric definitions, quality thresholds and special cases. For a local readiness check, run `python3 scripts/check.py`. The development repository also supports `python3 -m unittest discover -s tests -p 'test_review.py' -v`. Report which tests actually ran. Do not present synthetic validation as a real speaker review.

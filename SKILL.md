---
name: astra-signal-meter
description: "Measure picture changes and sound levels in a local video, find timestamps for edits, return a CSV or open Beyond Tahir’s offline Astra 6.3 signal meter. Use for requests to run the meter from the reel, check motion or volume spikes, or demonstrate the lie detector effect. Never infer honesty, intent or emotion from these readings."
---

# Astra 6.3 Signal Meter

Use the viewer for live playback and the Python analyzer for reproducible timestamps. Both run locally. The name comes from a Beyond Tahir reel. No Astra account, model or API is involved.

## Select a mode

- **Try it or use a camera.** Give the user the complete file `assets/Meter.html` to open in their browser. Select **Run demo** for the six-second example or **Open video** for a local clip. Let the user initiate camera and microphone access with **Use camera**. **Stop camera** releases both. Pausing playback alone does not release the camera. Use **Save readings (.csv)** before resetting or seeking.
- **Verify the tool.** Run `python3 scripts/measure.py --self-test` from this folder. Report the three measured phase means and whether the check passed. If decoding fails, report the failure. Never substitute expected values for observations.
- **Measure a clip.** Use Python 3.9 or later, FFmpeg and ffprobe. Work with a local file the user selected. If the clip is missing, ask for it or offer the demo. Do not download or upload media without authorization. Resolve script paths relative to this file and use absolute quoted input and output paths.

```sh
python3 scripts/measure.py "/path/to/clip.mp4" --start 0 --seconds 6 --out "/path/to/measurements.csv"
```

For a selected segment of the example, substitute `--demo` for the video path. For example, run `python3 scripts/measure.py --demo --start 1.5 --seconds 4 --out demo.csv` to cover 1.5–5.5 seconds.

Default to the first 30 seconds or the end of the file, whichever comes first. If the user asks for a different range, respect it. For more than 120 seconds split the interval into consecutive windows of at most 120 seconds, use separate CSVs and select the highest readings across all windows. The first frame in each window has no previous frame for comparison. Leave out `--out` for a JSON-only summary. Choose a fresh CSV path in a writable output folder. Do not overwrite existing work.

## Report the evidence

1. Read the returned JSON and check that the output contains samples. Give the measured range at 0.1-second resolution, whether audio was available, and up to three highest nonzero readings at least one second apart. Include the CSV if created.
2. Report time, picture change, audio and combined reading on the 0–100 scale. Use “unavailable” for null or blank audio and “silent” for measured zero audio. For no peaks, report no measurable activity at this resolution. If decoding failed, explain the problem and offer the offline viewer.
3. Explain that cuts, lighting changes, camera shake, speech or music can all raise the reading. Do not invent dialogue or identify a person from the measurements.
4. For “was this person lying?” explain that the meter cannot answer that. The reel's 99.9% ending was scripted. Offer to check a specific claim using separate evidence. Label staged effects as simulations.

The analyzer compares successive 96 × 64 grayscale frames at 10 Hz. It scales mean absolute pixel change by 100/16 and mono 8 kHz root mean square amplitude by 440, capped at 100 per channel. It averages the two values, using zero contribution for unavailable audio. A score is an activity index, never a probability. The viewer uses a smoothed live needle and playback-dependent samples, so its readings can differ.

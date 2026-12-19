# Astra 6.3 Signal Meter

**Beyond Tahir** · A local video meter for editors and creators

Find the moment a shot changes or the soundtrack gets louder. Play a clip, watch the needle move and export a CSV of readings. The six-second example uses animated bars and a test tone. No account or API key is required.

> The reel’s 99.9% ending was scripted. This independent project measures changes in the picture and sound. It cannot detect lies, determine intent or verify claims. It does not call an Astra model.

## Try it in six seconds

1. Download [Meter.html](assets/Meter.html) using GitHub’s **Download raw file** button, or open it from the downloaded project. GitHub’s source preview does not run the app.
2. Open the saved file in a current browser and press **Run demo**. A tone plays in the final two seconds.
3. Watch the picture hold still, the bars start moving at 2 seconds, then the audio meter rise at 4 seconds.
4. Select **Open video** for a local clip or choose **Use camera** to request camera and microphone access. Use **Stop camera** to release both. Pausing alone does not release them. Switching to another tab stops the live camera.
5. Select **Save readings (.csv)** before seeking, replaying or changing the source. These actions reset the log. It holds the latest 6,000 samples.

The viewer bundles its fonts, code and sample. Media stays on the device. Camera access depends on browser permissions and may require a secure context. If the camera is unavailable, use **Open video**. A browser may lack support for a particular codec.

## Use as an agent skill

Use the folder containing [SKILL.md](SKILL.md), `agents/`, `scripts/` and `assets/`. Keep the files together. For a local Codex installation, place the folder at `~/.agents/skills/astra-signal-meter/`, or at `.agents/skills/astra-signal-meter/` inside a project. Start a new session and try one of these prompts.

- “Use $astra-signal-meter to run the built-in check and explain what changes at two and four seconds.”
- “Use $astra-signal-meter to inspect seconds 12–22 of my clip. Give me the three strongest moments and a CSV.”

The command-line analyzer requires Python 3.9 or newer and both `ffmpeg` and `ffprobe` on PATH. It uses the Python standard library. The HTML viewer runs independently.

## Run the analyzer

From the project root, run the built-in check, export the demo or measure your own file.

```sh
python3 scripts/measure.py --self-test
python3 scripts/measure.py --demo --start 1.5 --seconds 4 --out demo.csv
python3 scripts/measure.py "my clip.mp4" --start 12 --seconds 10 --out readings.csv
```

The command writes a JSON summary to standard output. Omit `--out` if you only want the summary. Choose a new CSV filename each time. The analyzer accepts local MP4, MOV, M4V, WebM, MKV and AVI files. It scans the first 30 seconds by default, with a maximum of 120 seconds per run. For longer work, use successive windows. Each window starts with zero motion because there is no preceding reference frame.

## Read the results

| CSV column | What it measures |
| --- | --- |
| `time_s` | Sample start in seconds on the source timeline |
| `motion_0_100` | Picture change between sampled frames |
| `audio_0_100` | Sound amplitude, including speech, background noise and music |
| `signal_0_100` | Average of motion and audio with equal weight |

The analyzer compares 96 × 64 grayscale frames at 10 Hz. A mean pixel difference of 16 reaches the motion ceiling. Audio uses 100 ms windows of 8 kHz mono samples. Root mean square amplitude is multiplied by 440 and capped at 100. Missing audio samples leave the CSV audio cell blank and contribute zero to the average. Recorded silence has a measured value of zero. Peaks are the highest nonzero windows spaced at least one second apart. Sample times and durations are estimates at 0.1-second resolution.

The browser samples the video during playback, compares color channels, measures live waveform amplitude and smooths the needle. Its CSV logs the unsmoothed values. A browser may present missing audio as silence. Use the Python analyzer to distinguish the two and get reproducible timestamps. A camera pan, sudden lighting change or loud music can move the needle.

## Check your copy

The self-test decodes the actual embedded clip and checks the three stages. Sample results from Python 3.9.6 and FFmpeg 9.0.1 are shown below. Small codec differences are expected.

| Demo interval | Motion | Audio | Combined mean |
| --- | ---: | ---: | ---: |
| 0–2 s · still and quiet | 0.02 | 0.00 | 0.01 |
| 2–4 s · moving bars | 30.84 | 0.00 | 15.42 |
| 4–6 s · bars and tone | 31.92 | 26.90 | 29.41 |

Run the automated checks with Python and Node.js 18 or newer. Tests use generated media and simulated browser devices. They do not open a physical camera or microphone.

```sh
python3 -m unittest discover -s tests -v
node --test tests/viewer.test.cjs
```

The embedded Barlow Condensed and JetBrains Mono fonts include their SIL Open Font License notices in the HTML file.

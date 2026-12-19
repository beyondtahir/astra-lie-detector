![Beyond Tahir · Astra Lie Detector · Face and voice analysis](docs/images/astra.jpg)

# Astra Lie Detector

**The meter from Beyond Tahir’s reel, built for GPT-6.3 Astra in Codex and ChatGPT Work.**

Give it 20 seconds of a talking-head video. It finds moments worth replaying, shows what changed in the picture and sound, and suggests one thing to try on your next take.

> **Can it catch a lie?** No. The 99.9% verdict in the reel was scripted. The meter measures changes in a recording. It cannot determine honesty, intent or emotion.

**[Get the skill](downloads/astra-signal-meter-v2.zip?raw=true)** · **[Try the sample report](examples/review.html?raw=true)** · **[Try the original meter](assets/Meter.html?raw=true)**

Download the HTML files and open them in a browser. If GitHub shows the source code, select **Download raw file**. Both demos work offline without a camera, a personal recording or an API key.

## The five-second experiment

Can we make the face and voice tracks jump together without anyone speaking on camera? We used a still photo, changed a small patch over the lower face and added synthetic speech.

![Three synchronized tracks from a controlled test. At 3.1 seconds the lower face changes by 18.89 gray levels, the sound reaches −16.7 dBFS and estimated pitch is 167 Hz.](docs/images/timeline.svg)

**At 3.1 seconds**, the sound rose by 11.5 dB in one tenth of a second. The lower part of the picture changed at the same time. We know exactly why because we made the edit. On a real recording, this is where you would replay the cut.

| Replay | What the meter picked up | What to check in your edit |
| --- | --- | --- |
| 0.0–0.5 s | Half a second of quiet before the audio starts | Would trimming the opening improve the hook? |
| 3.0–3.1 s | A sudden volume rise and a change in the lower face | Does the cut sound natural on headphones? |
| 4.2–5.0 s | Eight tenths of a second of quiet at the end | Does the pause help the punchline land? |

Explore the [50 measurements](examples/timeline.csv), [summary](examples/summary.json) or [method and thresholds](references/measurements.md). A blank pitch value means the estimate was unavailable.

## Review your own clip

1. Select **GPT-6.3 Astra** in Codex or ChatGPT Work. Use a workspace that can run Python and FFmpeg.
2. Download the [skill ZIP](downloads/astra-signal-meter-v2.zip?raw=true). In **Codex**, extract its `astra-signal-meter` folder under your project’s `.agents/skills/`. In **ChatGPT Work**, upload the ZIP through Skills if your workspace supports skill uploads.
3. Attach a 10–20 second clip with one person facing the camera. For clearer pitch readings, use the take before adding music. Choose **Astra 6.3 · Face & Voice** or paste this request.

> Use $astra-signal-meter to review the first 20 seconds of my clip. Pick up to three moments worth replaying. Give me timestamps, tell me what changed and suggest one edit I can try. Include the interactive report and CSV.

The skill keeps its install name, `astra-signal-meter`. It checks the selected host and model before reading a clip. If the host hides the model name, it asks you to confirm the selection. This check cannot authenticate or change the model.

### What you get back

| File | Use it to |
| --- | --- |
| [review.html](examples/review.html?raw=true) | Jump to a marked moment and compare face movement, framing, sound level and pitch. |
| [timeline.csv](examples/timeline.csv) | Inspect individual readings every 100 milliseconds against the original clip time. |
| [summary.json](examples/summary.json) | Check quiet sections, usable face comparisons, pitch coverage and audio peaks. |

## The original six-second meter

[![Screenshot of the browser meter at 4.23 seconds with moving colored bars, a dial and separate motion and audio readings](docs/images/meter.jpg)](assets/Meter.html?raw=true)

Open [Meter.html](assets/Meter.html?raw=true) and press **Run demo**. The picture holds still for two seconds. Then the bars move. At four seconds a tone joins them. Watch the two readings separately to see which one moves the needle.

The browser dial combines scene movement and sound level. For separate face and voice measurements, use the Python skill above.

## Before you share a report

Use recordings you have permission to review. The scripts process files in the host’s execution environment, which can be remote in a cloud workspace. The analyzer makes no network requests and removes temporary decoded media. Reports contain measurements and notes without source frames or audio. Keep personal reports private.

Shadows can change the face track, music can register as pitch and a camera bump can shift the framing. The software cannot identify a person or establish who made a sound. Never use the readings to judge credibility or make decisions about someone.

<details>
<summary><strong>Set up Python and check the installation</strong></summary>

Use Python 3.9+, FFmpeg and ffprobe. From the skill folder, create an isolated environment with NumPy and OpenCV.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/check.py
```

On Windows, use `.venv\Scripts\python.exe`. The readiness check tests the face detector on a blank image and measures a 160 Hz reference tone. Tell the agent to use this environment when running [the review script](scripts/review.py).

</details>

<details>
<summary><strong>Run the developer tests</strong></summary>

Use the full repository with dependencies installed and Node.js 18 or later. From the project root, run these commands.

```sh
.venv/bin/python -m unittest discover -s tests -v
node --test tests/*.test.cjs
```

For the optional face-detection tests, set `ASTRA_TEST_FACE` to a local copy of the scikit-image `astronaut.png` test image. Tests cover signal measurements, missing data, session checks, exports and viewer interactions. They do not test deception detection.

Read the [skill instructions](SKILL.md) for session handling and the [measurement notes](references/measurements.md) for limitations. The original meter includes its font licenses. No personal footage is bundled.

</details>

---

**Beyond Tahir** · Astra 6.3 · Face & Voice

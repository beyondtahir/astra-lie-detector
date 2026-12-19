![Beyond Tahir · Astra Lie Detector · Face and voice analysis](docs/images/astra.jpg)

# Astra Lie Detector

**Face and voice analysis for GPT-6.3 Astra in Codex and ChatGPT Work.**

What changed as the speaker answered a question? Give Beyond Tahir’s video analysis skill a 10–20 second clip of one person speaking. Astra marks shifts in facial movement, pitch and volume on a timeline, along with pauses. Pick a timestamp to review the expression and the words around it.

**[Get the skill](downloads/astra-signal-meter-v2.zip?raw=true)** · **[Try the sample report](examples/review.html?raw=true)** · **[Try the original meter](assets/Meter.html?raw=true)**

Download the HTML files and open them in a browser. If GitHub shows the source code, select **Download raw file**. Both demos work offline with the included examples.

## How Astra Lie Detector works

The Python analyzer uses FFmpeg to sample the clip every 100 milliseconds. Astra uses those readings to point you to moments worth replaying.

| What to review | How Astra checks it |
| --- | --- |
| Facial expressions | OpenCV locates a face and aligns consecutive views. The analyzer measures how much the upper and lower face regions change, so you can replay the expression in context. |
| Face position | It tracks how far the center of the face moves relative to its width. A shift of 5% or more in a tenth of a second can trigger a marker. |
| Voice pitch and volume | It estimates pitch in hertz and measures sound level in dBFS. It flags sudden changes, including a rise of at least 10 dB that reaches −35 dBFS or louder. |
| Pauses | It marks quiet stretches of at least 0.4 seconds using a threshold based on the recording’s sound level. |
| Spoken words | When the workspace lets Astra hear the clip or you supply a timestamped transcript, ask it to quote the words around a marker and compare them with the question and the pause. |

**How does Astra pick a moment?** It gives priority to audio near full scale and moments when several changes coincide. The report highlights up to five moments at least one second apart and lists quiet intervals separately. Each marker shows what changed and when. To verify a claim, compare the speaker’s exact words with independent evidence.

### A five-second test with synthetic speech

Can we make the face and voice tracks jump together without anyone speaking on camera? We used a still photo, changed a small patch over the lower face and added synthetic speech.

![Three synchronized tracks from a controlled test. At 3.1 seconds the lower face changes by 18.89 gray levels, the sound reaches −16.7 dBFS and estimated pitch is 167 Hz.](docs/images/timeline.svg)

**At 3.1 seconds**, the sound rose by 11.5 dB in one tenth of a second. The lower part of the picture changed at the same time. We know exactly why because we made the edit. On a real recording, this is where you would replay the cut.

| Replay | What the meter picked up | What to check in your edit |
| --- | --- | --- |
| 0.0–0.5 s | Half a second of quiet before the audio starts | Would trimming the opening improve the hook? |
| 3.0–3.1 s | A sudden volume rise and a change in the lower face | Does the cut sound natural on headphones? |
| 4.2–5.0 s | Eight tenths of a second of quiet at the end | Does the pause help the punchline land? |

Explore the [50 measurements](examples/timeline.csv), [summary](examples/summary.json) or [method and thresholds](references/measurements.md). A blank pitch value means the estimate was unavailable.

## Install the skill in Codex or ChatGPT Work

1. Select **GPT-6.3 Astra** in Codex or ChatGPT Work. Use a workspace that can run Python and FFmpeg.
2. Download the [skill ZIP](downloads/astra-signal-meter-v2.zip?raw=true). In **Codex**, extract its `astra-signal-meter` folder under your project’s `.agents/skills/`. In **ChatGPT Work**, upload the ZIP through Skills if your workspace supports skill uploads.
3. Attach a 10–20 second clip with one person facing the camera. For clearer pitch readings, use the take before adding music. Choose **Astra 6.3 · Face & Voice** or paste this request.

> Use $astra-signal-meter to review the first 20 seconds of this answer. Pick up to three moments where the speaker pauses or their face or voice changes. Give me the timestamps and describe what changed. If you can hear the clip or have a transcript, quote the exact words around each moment. Include the interactive report and CSV.

The skill uses the install name `astra-signal-meter`. It checks the selected host and model before reading a clip. If the host hides the model name, it asks you to confirm the selection.

### Read your video analysis report

| File | Use it to |
| --- | --- |
| [review.html](examples/review.html?raw=true) | Jump to a marked moment and compare face movement, framing, sound level and pitch. |
| [timeline.csv](examples/timeline.csv) | Inspect individual readings every 100 milliseconds against the original clip time. |
| [summary.json](examples/summary.json) | Check quiet sections, usable face comparisons, pitch coverage and audio peaks. |

## Try the offline motion and audio meter

[![Screenshot of the browser meter at 4.23 seconds with moving colored bars, a dial and separate motion and audio readings](docs/images/meter.jpg)](assets/Meter.html?raw=true)

Open [Meter.html](assets/Meter.html?raw=true) and press **Run demo**. The picture holds still for two seconds. Then the bars move. At four seconds a tone joins them. Watch the two readings separately to see which one moves the needle.

The browser dial combines scene movement and sound level. For separate face and voice measurements, use the Python skill above.

## Where does the skill process my video?

The scripts run wherever your workspace runs Python. That can be your computer or a remote server in a cloud workspace. The analyzer processes the file there and removes temporary decoded media. Reports contain measurements and notes. The source frames and audio stay out of the report. Review recordings with permission and keep personal reports private.

Shadows can change the face track, music can register as pitch and a camera bump can shift the framing. Replay the original clip to check for these effects. Keep judgments about a person’s credibility separate from the meter readings.

<details>
<summary><strong>Set up Python and check the installation</strong></summary>

Install FFmpeg and ffprobe first. For the tested setup, use Python 3.12 and the [dependency lock file](requirements-lock.txt) included in the skill ZIP. It pins NumPy and OpenCV and lets pip verify the downloaded packages against their SHA-256 hashes.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements-lock.txt
.venv/bin/python -m pip check
.venv/bin/python scripts/check.py
```

On Windows, create the environment with `py -3.12 -m venv .venv` and use `.venv\Scripts\python.exe` for the remaining commands. For another Python version (3.9+) or a platform that needs different wheels, create a fresh environment with that interpreter and use `python -m pip install -r requirements.txt` inside it. The [version ranges](requirements.txt) allow the exact packages to vary.

The readiness check tests the face detector on a blank image and measures a 160 Hz reference tone. Tell the agent to use this environment when running [the review script](scripts/review.py).

</details>

<details>
<summary><strong>Run the developer tests</strong></summary>

Use the full repository with dependencies installed and Node.js 18 or later. From the project root, run these commands.

```sh
.venv/bin/python -m unittest discover -s tests -v
node --test tests/*.test.cjs
```

For the optional face-detection tests, set `ASTRA_TEST_FACE` to a local copy of the scikit-image `astronaut.png` test image. Tests cover signal measurements, missing data, session checks, exports and viewer interactions.

Read the [skill instructions](SKILL.md) for session handling and the [measurement notes](references/measurements.md) for thresholds and limitations. The original meter includes its font licenses. The examples use controlled test material.

</details>

## License and security

You may use Astra for personal and commercial work, including paid client projects. Redistribution or resale of the software or skill requires permission from Beyond Tahir. See the [license](LICENSE) for copying and distribution terms.

Use the [private reporting instructions](SECURITY.md) for security issues. Keep sensitive details and personal recordings out of public discussions.

---

**Beyond Tahir** · Astra 6.3 · Face & Voice

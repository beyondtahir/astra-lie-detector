#!/usr/bin/env python3
"""Measure picture changes and sound in local clips. Python 3.9+, FFmpeg and ffprobe."""
import argparse
import array
import base64
import csv
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

RATE = 10
SIZE = 96 * 64
WINDOW = 8000 // RATE
HEADER = ("time_s", "motion_0_100", "audio_0_100", "signal_0_100")
LIMITS = ["-protocol_whitelist", "file,pipe", "-format_whitelist", "mov,avi,matroska,webm"]
MEANING = "Picture change and audio level only. These signals cannot determine honesty."


def invoke(tool, args):
    cmd = [tool, "-v", "error"] + args
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False, timeout=180)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace")[:400] or "Unsupported input.")
    return result.stdout


def require_tools():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise ValueError(f"{tool} is missing. Install FFmpeg or open assets/Meter.html.")


def validate_interval(start, seconds):
    if (isinstance(start, bool) or isinstance(seconds, bool)
            or not isinstance(start, (int, float))
            or not isinstance(seconds, (int, float))
            or not math.isfinite(start) or not math.isfinite(seconds)
            or not 0 <= start <= 1e9 or not 0.1 <= seconds <= 120):
        raise ValueError("Use a non-negative start and a length from 0.1 to 120 seconds.")


def inspect_video(source):
    if not source.is_file():
        raise ValueError("Choose an existing local video.")
    if source.suffix.lower() not in (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"):
        raise ValueError("Choose MP4, MOV, M4V, WebM, MKV or AVI.")
    meta = json.loads(invoke("ffprobe", LIMITS + [
        "-show_entries", "stream=codec_type:stream_disposition=attached_pic",
        "-of", "json", str(source.resolve())]))
    streams = meta.get("streams", [])
    if not any(s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
               for s in streams):
        raise ValueError("No playable video stream found.")
    return any(s.get("codec_type") == "audio" for s in streams)


def extract(source, start, seconds, audio, tmp):
    # One decode, capped parallelism, no persistent video or microphone samples.
    command = ["-nostdin", "-xerror", "-threads", "1", "-filter_threads", "1",
               "-ss", f"{start:.6f}", *LIMITS, "-i", str(source.resolve())]
    duration = ["-t", f"{seconds:.6f}"]
    command += [*duration, "-map", "0:V:0", "-an", "-vf",
                "fps=10,scale=96:64:flags=area,format=gray", "-threads", "1",
                "-pix_fmt", "gray", "-f", "rawvideo", str(tmp / "video.raw")]
    if audio:
        command += [*duration, "-map", "0:a:0", "-vn", "-af",
                    "aresample=8000:async=1:first_pts=0", "-ar", "8000", "-ac", "1",
                    "-f", "s16le", str(tmp / "audio.raw")]
    invoke("ffmpeg", command)


def score_frames(tmp, start, seconds, audio):
    rows = []
    previous = None
    sound = (tmp / "audio.raw").read_bytes() if audio else b""
    with (tmp / "video.raw").open("rb") as video:
        for i in range(math.ceil(seconds * RATE)):
            frame = video.read(SIZE)
            if len(frame) != SIZE:
                break
            change = 0 if previous is None else sum(abs(a-b) for a, b in zip(previous, frame)) / SIZE
            previous = frame
            motion = min(100.0, change * 100 / 16)
            chunk = sound[i*2*WINDOW:(i+1)*2*WINDOW]
            # A truncated final sample is incomplete data, not a crash.
            pcm = array.array("h", chunk[:len(chunk) - len(chunk) % 2])
            if sys.byteorder != "little":
                pcm.byteswap()
            level = None
            if pcm:
                rms = math.sqrt(sum(x*x for x in pcm) / len(pcm)) / 32768
                level = min(100.0, rms * 440)
            signal = (motion + (level or 0.0)) / 2
            rows.append((round(start + i / RATE, 6), round(motion, 2),
                         None if level is None else round(level, 2), round(signal, 2)))
    if not rows:
        raise ValueError("No frames in this interval. Check the start time and clip length.")
    return rows


def peak_rows(rows):
    # Compare sample numbers so 1.2 - 0.2 and 4.1 - 3.1 have identical spacing rules.
    indices = []
    for i in sorted(range(len(rows)), key=lambda n: -rows[n][3]):
        if rows[i][3] <= 0:
            break
        if all(abs(i - j) >= RATE for j in indices):
            indices.append(i)
        if len(indices) == 3:
            break
    return [dict(zip(("time_s", "motion", "audio", "signal"), rows[i])) for i in indices]


def analyze(source, start, seconds):
    validate_interval(start, seconds)
    require_tools()
    audio = inspect_video(source)
    with TemporaryDirectory(prefix="signal-") as folder:
        tmp = Path(folder)
        extract(source, start, seconds, audio, tmp)
        rows = score_frames(tmp, start, seconds, audio)
    span = round(min(seconds, len(rows) / RATE), 6)
    report = dict(windows=len(rows), start_s=start, analyzed_s=span,
                  end_s=round(start + span, 6), sample_rate_hz=RATE, audio_track=audio,
                  windows_with_audio=sum(r[2] is not None for r in rows),
                  peaks=peak_rows(rows), meaning=MEANING)
    return report, rows


def save_csv(out, rows):
    if out.suffix.lower() != ".csv":
        raise ValueError("Output must end in .csv.")
    with out.open("x", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerows(rows)


def demo_bytes():
    html = (Path(__file__).resolve().parents[1] / "assets" / "Meter.html").read_text(encoding="utf-8")
    match = re.search(r"data:video/mp4;base64,([a-zA-Z0-9+/=]+)", html)
    if not match:
        raise ValueError("Embedded demo clip missing from assets/Meter.html.")
    return base64.b64decode(match.group(1), validate=True)


def self_test():
    with TemporaryDirectory(prefix="signal-test-") as folder:
        path = Path(folder) / "six seconds.mp4"
        path.write_bytes(demo_bytes())
        report, rows = analyze(path, 0, 6)
    if len(rows) != 60 or report["windows_with_audio"] != 60:
        raise ValueError("Self-test failed. Expected 60 complete audio and video samples.")
    stages = {}
    for i, name in enumerate(("still", "movement", "movement_and_tone")):
        chunk = rows[i*20:(i+1)*20]
        stages[name] = {key: round(sum(row[j] for row in chunk) / 20, 2)
                        for j, key in enumerate(("motion", "audio", "signal"), 1)}
    still, moving, both = stages.values()
    checks = {"quiet baseline": max(still["motion"], still["audio"]) < 1,
              "movement without tone": moving["motion"] > 10 and moving["audio"] < 1,
              "movement with tone": both["motion"] > 10 and both["audio"] > 10,
              "rising signal": still["signal"] < moving["signal"] < both["signal"]}
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise ValueError("Self-test failed on " + ", ".join(failed))
    report.update(self_test="passed", phase_means=stages)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, nargs="?")
    parser.add_argument("--start", type=float, help="First second, default 0")
    parser.add_argument("--seconds", type=float, help="0.1 to 120 seconds, default 30")
    parser.add_argument("--out", type=Path, help="Fresh CSV file (optional)")
    parser.add_argument("--demo", action="store_true", help="Measure the embedded example like any other video")
    parser.add_argument("--self-test", action="store_true", help="Check the embedded six-second demo")
    args = parser.parse_args()
    try:
        if args.self_test:
            if args.demo or any(x is not None for x in (args.video, args.out, args.start, args.seconds)):
                parser.error("Use --self-test on its own.")
            report = self_test()
        else:
            if bool(args.video) == args.demo:
                parser.error("Choose one local clip, --demo or --self-test.")
            if args.out:
                if args.out.exists() or args.out.is_symlink():
                    raise ValueError("Output exists. Choose a fresh CSV path.")
                if args.out.suffix.lower() != ".csv" or not args.out.parent.is_dir():
                    raise ValueError("Use a new .csv file in an existing folder.")
            start = 0 if args.start is None else args.start
            duration = 30 if args.seconds is None else args.seconds
            if args.demo:
                with TemporaryDirectory(prefix="signal-demo-") as folder:
                    demo = Path(folder) / "demo.mp4"
                    demo.write_bytes(demo_bytes())
                    report, rows = analyze(demo, start, duration)
            else:
                report, rows = analyze(args.video, start, duration)
            if args.out:
                save_csv(args.out, rows)
                report["csv"] = str(args.out)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Signal meter: {exc}\n")


if __name__ == "__main__":
    main()

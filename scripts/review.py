#!/usr/bin/env python3
"""Create a private face and voice review for a clip selected in Codex or ChatGPT Work."""
import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[key] = "1"

from runtime import HOSTS, require_session

try:
    import numpy as np
    from signals import HZ, EDGE, AUDIO, PERIOD, FaceTrack, sound_features
except ImportError as exc:
    raise SystemExit(f"Missing dependency ({exc}). Install the packages listed in requirements.txt.")

LIMITS = ["-protocol_whitelist","file,pipe","-format_whitelist","mov,avi,matroska,webm"]
NOTICE = ("These observations describe visible changes and sound. They cannot establish honesty, "
          "intent, emotional state, identity or who produced the audio.")


def run(tool, args, timeout=120):
    result = subprocess.run([tool, "-v", "error", *args], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace")[:360] or "Media decoding failed.")
    return result.stdout


def extract(video, start, duration, tmp):
    if (isinstance(start, bool) or isinstance(duration, bool)
            or not isinstance(start, (int, float))
            or not isinstance(duration, (int, float))
            or not (math.isfinite(start) and math.isfinite(duration))
            or not (0 <= start < 1e8 and .1 <= duration <= 120)):
        raise ValueError("Use a non-negative start and a length of 0.1 to 120 seconds.")
    if not video.is_file() or video.suffix.lower() not in {".mov",".mp4",".m4v",".mkv",".avi",".webm"}:
        raise ValueError("Choose a local MP4, MOV, M4V, MKV, AVI or WebM file.")
    if not all(shutil.which(tool) for tool in ("ffmpeg","ffprobe")):
        raise ValueError("FFmpeg and ffprobe must be installed.")
    src = str(video.resolve())
    info = json.loads(run("ffprobe", [*LIMITS, "-show_entries",
                       "format=start_time:stream=codec_type,start_time:stream_disposition=attached_pic", "-of", "json", src],30))
    streams = info.get("streams",[])
    def offset(item):
        try:
            return float(item.get("start_time",0))
        except (TypeError, ValueError):
            return 0.0
    origin = offset(info.get("format",{}))
    if not any(t["codec_type"]=="video" and not t.get("disposition",{}).get("attached_pic") for t in streams):
        raise ValueError("No video stream found.")
    first_video = next(t for t in streams if t["codec_type"]=="video" and
                       not t.get("disposition",{}).get("attached_pic"))
    first_audio = next((t for t in streams if t["codec_type"]=="audio"),None)
    audio = first_audio is not None
    audio_start = max(0.0,offset(first_audio or {})-origin)
    video_start = max(0.0,offset(first_video)-origin)
    if video_start >= start+duration:
        raise ValueError("Selected interval is before the picture starts.")
    actual_start = max(video_start,start)
    duration -= actual_start-start
    start = actual_start
    length = ["-t",f"{duration:.6f}"]
    vf = (f"fps={HZ},scale={EDGE}:{EDGE}:force_original_aspect_ratio=decrease:"
          f"force_divisible_by=2:flags=area,pad={EDGE}:{EDGE}:(ow-iw)/2:(oh-ih)/2,format=gray")
    args = ["-nostdin","-xerror","-threads","1","-filter_threads","1","-ss",f"{start:.6f}",
            *LIMITS,"-i",src,*length,"-map","0:V:0","-an","-vf",vf,"-threads","1",
            "-pix_fmt","gray","-f","rawvideo",str(tmp/"frames.raw")]
    if audio:
        args.extend([*length,"-map","0:a:0","-vn","-af",f"aresample={AUDIO}:async=1:first_pts=0",
                     "-ar",str(AUDIO),"-ac","1","-f","s16le",str(tmp/"sound.raw")])
    run("ffmpeg",args)
    return audio, audio_start, actual_start, duration


def analyze(video, start=0, duration=20):
    rows = []
    tracker = FaceTrack()
    with TemporaryDirectory(prefix="astra-meter-") as location:
        tmp = Path(location)
        audio,audio_start,start,duration = extract(video,start,duration,tmp)
        pcm = np.fromfile(tmp/"sound.raw",dtype="<i2") if audio else np.array([],dtype="<i2")
        with (tmp/"frames.raw").open("rb") as f:
            initial = max(0,round((audio_start-start)*AUDIO))
            for i in range(math.ceil(duration * HZ)):
                data = f.read(EDGE*EDGE)
                if not data:
                    break
                if len(data)!=EDGE*EDGE:
                    raise ValueError("Incomplete video frame.")
                frame = np.frombuffer(data,dtype=np.uint8).reshape(EDGE,EDGE)
                features = tracker.step(frame)
                acoustic = sound_features(pcm[max(initial,i*PERIOD):(i+1)*PERIOD])
                rows.append(dict(time_s=round(start+i/HZ,6), **features, **acoustic))
    if not rows:
        raise ValueError("No frames at that time. Check the selected range.")
    return summarize(rows, audio, duration), rows


def percentile(values, level):
    clean = [v for v in values
             if isinstance(v, (int, float)) and not isinstance(v, bool)
             and math.isfinite(v)]
    return round(float(np.percentile(clean,level)),2) if clean else None


def intervals(rows, field, condition, minimum, end):
    spans, begin = [], None
    for k in range(len(rows)+1):
        yes = k < len(rows) and condition(rows[k][field])
        if yes and begin is None:
            begin = k
        elif not yes and begin is not None:
            stop = rows[k]["time_s"] if k < len(rows) else end
            if stop-rows[begin]["time_s"] >= minimum-1e-6:
                spans.append([rows[begin]["time_s"],stop])
            begin = None
    return spans


def summarize(rows, audio, duration):
    if not rows:
        raise ValueError("No samples to summarize.")
    # A non-finite measurement is missing data, not silence or a peak;
    # leaving it in would poison percentiles and break JSON export.
    for r in rows:
        for key in ("level_dbfs", "pitch_hz", "upper_change", "lower_change", "shift_pct"):
            value = r.get(key)
            if isinstance(value, float) and not math.isfinite(value):
                r[key] = None
    start = rows[0]["time_s"]
    end = round(start + min(duration,len(rows)/HZ),6)
    def column(key):
        return [row[key] for row in rows]
    loud = percentile(column("level_dbfs"),90)
    threshold = round(min(-35, max(-60, loud-24)),1) if loud is not None else None
    for r in rows:
        r["quiet"] = r["level_dbfs"] <= threshold if r["level_dbfs"] is not None else None
        if r["quiet"]:
            r["pitch_hz"] = None
    pitch_values = [v for v in column("pitch_hz") if v is not None]
    quiet = intervals(rows,"quiet",lambda v:v is True,.4,end)
    no_face = intervals(rows,"face_count",lambda v:v==0,.5,end)
    multiple = intervals(rows,"face_count",lambda v:v>1,.2,end)
    candidates = []
    for i,r in enumerate(rows):
        # Separately measured changes. Neither a weighted score nor a truth prediction.
        notes = []
        if r["near_limit"]:
            notes.append("Audio near full scale")
        if r["shift_pct"] is not None and r["shift_pct"] >= 5:
            notes.append("Face position shifted")
        if r["lower_change"] is not None and r["lower_change"] >= 4 and r["pitch_hz"] is not None:
            notes.append("Lower-face region changed during periodic audio")
        if i:
            a,b=rows[i-1]["level_dbfs"],r["level_dbfs"]
            if a is not None and b is not None and b-a>=10 and b>=-35:
                notes.append("Sound rose by at least 10 dB")
            p,q = rows[i-1]["pitch_hz"], r["pitch_hz"]
            if p and q and 3<=abs(12*math.log2(q/p))<=9:
                notes.append("Estimated pitch shifted")
        if notes:
            candidates.append((i,notes))
    moments = []
    for i,notes in sorted(candidates,key=lambda c:(-int(rows[c[0]]["near_limit"] or 0),-len(c[1]),c[0])):
        if all(abs(i-j) >= HZ for j,_ in moments):
            moments.append((i,notes))
        if len(moments) == 5:
            break
    return dict(start_s=start,end_s=end,sample_count=len(rows),sample_rate_hz=HZ,
                one_face_samples=column("face_count").count(1),
                aligned_pairs=sum(x is not None for x in column("lower_change")),
                no_face_intervals_s=no_face,multiple_face_intervals_s=multiple,
                audio_track=audio,audio_samples=sum(x is not None for x in column("level_dbfs")),
                near_limit_samples=column("near_limit").count(True),
                quiet_threshold_dbfs=threshold,quiet_intervals_s=quiet,
                pitch_samples=len(pitch_values),median_pitch_hz=percentile(pitch_values,50),
                pitch_p10_hz=percentile(pitch_values,10),pitch_p90_hz=percentile(pitch_values,90),
                p90_level_dbfs=loud,lower_change_p90=percentile(column("lower_change"),90),
                upper_change_p90=percentile(column("upper_change"),90),
                moments=[dict(time_s=rows[i]["time_s"],observations=notes) for i,notes in sorted(moments)],
                limits=NOTICE)


def export(out, report, rows):
    if not rows:
        raise ValueError("No samples to export.")
    from report import render
    if out.exists() or out.is_symlink() or not out.parent.is_dir():
        raise ValueError("Choose a new output folder in an existing directory.")
    page = render(report,rows)
    out.mkdir(mode=0o700)
    try:
        with (out/"timeline.csv").open("x",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
        (out/"review.html").write_text(page,encoding="utf-8")
    except Exception:
        for name in ("timeline.csv","summary.json","review.html"):
            (out/name).unlink(missing_ok=True)
        out.rmdir()
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path)
    p.add_argument("--start",type=float,default=0)
    p.add_argument("--seconds",type=float,default=20)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--host",choices=HOSTS,required=True)
    p.add_argument("--model",required=True)
    p.add_argument("--selection",choices=("host","user-confirmed"),required=True)
    a=p.parse_args()
    try:
        session=require_session(a.host,a.model,a.selection)
        if a.out.exists() or a.out.is_symlink() or not a.out.parent.is_dir():
            raise ValueError("Use a fresh output directory under an existing folder.")
        report,rows=analyze(a.video,a.start,a.seconds)
        report["session"]=session
        export(a.out,report,rows)
        print(json.dumps(report,indent=2,allow_nan=False))
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as e:
        p.exit(1,f"Review unavailable: {e}\n")


if __name__=="__main__":
    main()

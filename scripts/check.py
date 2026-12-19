"""Check runtime prerequisites on synthetic inputs without reading a personal recording."""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['VECLIB_MAXIMUM_THREADS']='1'


def main():
    errors = []
    details = {'python':sys.version.split()[0]}
    for tool in ("ffmpeg","ffprobe"):
        details[tool] = bool(shutil.which(tool))
        if not details[tool]:
            errors.append(f"{tool} is missing from PATH")
    try:
        import signals
        details.update(numpy=signals.np.__version__, opencv=signals.cv.__version__)
        face = signals.FaceTrack()
        blank = signals.np.zeros((384,384),dtype=signals.np.uint8)
        if face.step(blank)['face_count']:
            errors.append("Unexpected detection on a blank frame")
        wave = signals.np.sin(2*signals.np.pi*160*signals.np.arange(800)/16000)
        details["reference_160_hz"] = signals.pitch(wave)
        if abs((details["reference_160_hz"] or 0)-160)>.5:
            errors.append("Pitch calibration failed")
    except (ImportError,RuntimeError,AttributeError) as exc:
        errors.append(str(exc))
    if not (Path(__file__).resolve().parents[1]/'assets'/'review.html').is_file():
        errors.append("Missing review template")
    print(json.dumps(dict(ready=not errors,checks=details,errors=errors),indent=2))
    return int(bool(errors))


if __name__=="__main__":
    sys.exit(main())

"""Measure visible changes and waveform properties, without face or speaker identification."""
import math
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
HZ, AUDIO, EDGE = 10, 16000, 384
PERIOD = AUDIO // HZ
PITCH_FLOOR, PITCH_CEILING = 70, 400


def pitch(segment):
    """Estimate a periodic component with a normalized difference function on 50 ms."""
    x = segment.astype(np.float64)
    x -= x.mean()
    if len(x) < 800 or np.mean(x*x) < 1e-6:
        return None
    hi = math.ceil(AUDIO / PITCH_FLOOR)
    spectrum = np.fft.rfft(x, n=2048)
    corr = np.fft.irfft(spectrum * spectrum.conj(), n=2048)[:hi+2]
    energy = np.r_[0.0, np.cumsum(x*x)]
    lags = np.arange(hi+2)
    diff = np.maximum(0, energy[len(x)-lags] + energy[-1] - energy[lags] - 2*corr)
    norm = diff[1:] * lags[1:] / np.maximum(np.cumsum(diff[1:]), 1e-15)
    norm = np.r_[1.0, norm]
    candidates = np.flatnonzero((norm[2:hi+1] < .20) &
                                 (norm[2:hi+1] < norm[1:hi]) &
                                 (norm[2:hi+1] <= norm[3:hi+2]))
    if not len(candidates):
        return None
    pos = int(candidates[0] + 2)
    a, b, c = norm[pos-1:pos+2]
    offset = (a-c)/(2*(a-2*b+c)) if a-2*b+c > 1e-9 else 0
    f0 = AUDIO / (pos + offset)
    return round(float(f0), 1) if PITCH_FLOOR-.2 <= f0 <= PITCH_CEILING+.2 else None


def sound_features(samples):
    if not len(samples):
        return dict(level_dbfs=None, pitch_hz=None, near_limit=None)
    x = samples.astype(np.float64)/32768
    rms = float(np.sqrt(np.mean(x*x)))
    estimates = [f for i in (0,400,800) if (f := pitch(x[i:i+800])) is not None]
    return dict(level_dbfs=round(20*math.log10(max(1e-5, rms)), 1),
                pitch_hz=round(float(np.median(estimates)),1) if estimates else None,
                near_limit=bool(np.max(np.abs(x)) >= .999))


def detection_model():
    filename = Path(cv.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv.CascadeClassifier(str(filename)) if filename.is_file() else None
    if detector is None or detector.empty():
        raise RuntimeError("Install the full opencv-python-headless wheel with cascade data.")
    return detector


def detect(frame, detector):
    boxes = detector.detectMultiScale(frame, scaleFactor=1.1, minNeighbors=6,
                                      minSize=(50, 50), flags=cv.CASCADE_SCALE_IMAGE)
    return [tuple(map(int, b)) for b in boxes]


def aligned_change(prev, image, box, new_box):
    """Estimate head and camera displacement, then compare corresponding face regions."""
    x, y, w, h = box
    u, v, a, b = new_box
    if not .72 <= a/w <= 1.4 or math.hypot(u+a/2-x-w/2,v+b/2-y-h/2) > .40*w:
        return {}
    mask = np.zeros_like(prev)
    mask[y+h//8:y+int(.86*h), x+w//8:x+int(.88*w)] = 255
    pts = cv.goodFeaturesToTrack(prev, maxCorners=60, qualityLevel=.012, minDistance=4, mask=mask)
    if pts is None or len(pts) < 8:
        return {}
    nxt, valid, err = cv.calcOpticalFlowPyrLK(prev,image,pts,None,winSize=(15,15),maxLevel=2)
    if nxt is None:
        return {}
    back, valid2, _ = cv.calcOpticalFlowPyrLK(image,prev,nxt,None,winSize=(15,15),maxLevel=2)
    if back is None:
        return {}
    keep = ((valid.ravel()>0) & (valid2.ravel()>0) & (err.ravel()<25)
            & (np.linalg.norm(pts-back, axis=2).ravel()<1.4))
    if int(keep.sum()) < 8:
        return {}
    M, inliers = cv.estimateAffinePartial2D(pts[keep],nxt[keep],method=cv.RANSAC,
                                             ransacReprojThreshold=2.0, maxIters=80)
    if M is None or int(inliers.sum()) < 7 or inliers.mean() < .55:
        return {}
    if not .82 < math.hypot(M[0,0],M[1,0]) < 1.22:
        return {}
    center = np.array([x+w/2,y+h/2])
    moved = M[:,:2] @ center + M[:,2]
    if np.linalg.norm(moved-np.array([u+a/2,v+b/2])) > .2*w:
        return {}
    registered = cv.warpAffine(image,M,(image.shape[1],image.shape[0]),
                              flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,
                              borderMode=cv.BORDER_REPLICATE)
    delta = registered[y:y+h,x:x+w].astype(np.float32)-prev[y:y+h,x:x+w]
    delta -= np.median(delta[h//6:5*h//6,w//5:4*w//5])
    delta = np.abs(delta)
    upper = delta[int(.22*h):int(.52*h),int(.14*w):int(.86*w)]
    lower = delta[int(.61*h):int(.91*h),int(.23*w):int(.77*w)]
    return dict(upper_change=round(float(upper.mean()),2),
                lower_change=round(float(lower.mean()),2),
                shift_pct=round(float(np.linalg.norm(moved-center))*100/w,2))


class FaceTrack:
    def __init__(self):
        self.detector = detection_model()
        self.previous = None

    def step(self, frame):
        boxes = detect(frame, self.detector)
        out = dict(face_count=len(boxes), upper_change=None, lower_change=None, shift_pct=None)
        if len(boxes) == 1:
            if self.previous is not None:
                prior, box = self.previous
                out.update(aligned_change(prior, frame, box, boxes[0]))
            self.previous = frame.copy(), boxes[0]
        else:
            self.previous = None
        return out

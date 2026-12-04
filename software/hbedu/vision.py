"""Coaxial dual-vision alignment: fiducial detection and pixel->stage calibration.

Pipeline (one call per alignment iteration):
  1. upper camera looks up at the die mark, lower camera looks down at the wafer mark (same probe, coaxial)
  2. NCC template matching (OpenCV TM_CCOEFF_NORMED) finds each mark to 1 px
  3. a 3x3 quadratic fit around the peak gives the sub-pixel position
  4. an affine calibration A*[u, v] + t maps pixels to stage micrometres for each camera
  5. the difference of the two marks (plus the die-to-wafer rotation from two mark pairs) is the correction
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - tests skip vision without OpenCV
    cv2 = None


def make_cross_mark(size: int = 41, arm: int = 4) -> np.ndarray:
    """A cross-in-box alignment mark, bright on dark, float32 in [0, 1]."""
    m = np.zeros((size, size), np.float32)
    c = size // 2
    m[c - arm // 2: c + arm // 2 + 1, 4:-4] = 1.0
    m[4:-4, c - arm // 2: c + arm // 2 + 1] = 1.0
    m[1:3, 1:-1] = m[-3:-1, 1:-1] = 0.6
    m[1:-1, 1:3] = m[1:-1, -3:-1] = 0.6
    return m


def render_mark(shape, center_xy, template, noise=0.02, blur=1.2, rng=None) -> np.ndarray:
    """Synthesise a camera frame with the mark at a sub-pixel position (bilinear shift + blur + noise)."""
    rng = np.random.default_rng() if rng is None else rng
    H, W = shape
    img = np.zeros((H, W), np.float32)
    th, tw = template.shape
    cx, cy = center_xy
    x0, y0 = int(np.floor(cx - tw / 2)), int(np.floor(cy - th / 2))
    fx, fy = (cx - tw / 2) - x0, (cy - th / 2) - y0
    # bilinear sub-pixel shift of the template
    t = template
    shifted = ((1 - fx) * (1 - fy) * t + fx * (1 - fy) * np.roll(t, 1, 1) + (1 - fx) * fy * np.roll(t, 1, 0)
               + fx * fy * np.roll(np.roll(t, 1, 0), 1, 1))
    img[y0:y0 + th, x0:x0 + tw] = shifted
    if cv2 is not None and blur > 0:
        img = cv2.GaussianBlur(img, (0, 0), blur)
    img += rng.normal(0, noise, img.shape).astype(np.float32)
    return img


def _subpixel_peak(r: np.ndarray, x: int, y: int) -> tuple[float, float]:
    """Separable parabola through the 3 samples around the peak in each axis."""
    def vertex(a, b, c):
        den = a - 2 * b + c
        return 0.0 if abs(den) < 1e-12 else 0.5 * (a - c) / den
    dx = vertex(r[y, x - 1], r[y, x], r[y, x + 1]) if 0 < x < r.shape[1] - 1 else 0.0
    dy = vertex(r[y - 1, x], r[y, x], r[y + 1, x]) if 0 < y < r.shape[0] - 1 else 0.0
    return x + dx, y + dy


@dataclass
class MarkResult:
    u: float          # px, mark centre
    v: float
    score: float      # NCC peak, 1.0 = perfect


def find_mark(img: np.ndarray, template: np.ndarray, min_score: float = 0.6) -> MarkResult:
    if cv2 is None:
        raise RuntimeError("OpenCV is required for find_mark")
    res = cv2.matchTemplate(img.astype(np.float32), template.astype(np.float32), cv2.TM_CCOEFF_NORMED)
    _, score, _, (x, y) = cv2.minMaxLoc(res)
    if score < min_score:
        raise MarkNotFound(f"NCC peak {score:.2f} < {min_score}")
    sx, sy = _subpixel_peak(res, x, y)
    th, tw = template.shape
    return MarkResult(sx + tw / 2, sy + th / 2, float(score))


class MarkNotFound(RuntimeError):
    pass


@dataclass
class AffineCal:
    """stage_um = A @ [u, v] + t, fitted by least squares from >= 3 point pairs."""
    A: np.ndarray
    t: np.ndarray
    rms_um: float

    @classmethod
    def fit(cls, px: np.ndarray, um: np.ndarray) -> "AffineCal":
        px, um = np.asarray(px, float), np.asarray(um, float)
        if len(px) < 3:
            raise ValueError("affine calibration needs at least 3 points")
        M = np.hstack([px, np.ones((len(px), 1))])
        sol, *_ = np.linalg.lstsq(M, um, rcond=None)
        A, t = sol[:2].T, sol[2]
        rms = float(np.sqrt(((M @ sol - um) ** 2).sum(1).mean()))
        return cls(A, t, rms)

    def __call__(self, u: float, v: float) -> np.ndarray:
        return self.A @ np.array([u, v]) + self.t


def calibrate_camera(true_A: np.ndarray, true_t: np.ndarray, template, n=9, step_um=20.0, rng=None,
                     shape=(240, 320)) -> AffineCal:
    """Move the piezo over an n-point grid, find the mark each time, fit the affine map (simulated camera)."""
    rng = np.random.default_rng(1) if rng is None else rng
    inv = np.linalg.inv(true_A)
    side = int(round(np.sqrt(n)))
    grid = [(i * step_um, j * step_um) for i in range(-(side // 2), side // 2 + 1) for j in range(-(side // 2), side // 2 + 1)]
    px, um = [], []
    for g in grid:
        uv = inv @ (np.array(g) - true_t)
        img = render_mark(shape, uv, template, rng=rng)
        m = find_mark(img, template)
        px.append((m.u, m.v))
        um.append(g)
    return AffineCal.fit(np.array(px), np.array(um))


def dual_vision_offset(cal_up: AffineCal, cal_dn: AffineCal, die_px, wafer_px) -> np.ndarray:
    """Die mark (upper camera) minus wafer mark (lower camera), in stage um. Both lists hold 2 marks -> dx, dy, dtheta."""
    d = np.array([cal_up(*p) for p in die_px])
    w = np.array([cal_dn(*p) for p in wafer_px])
    diff = d - w
    dx, dy = diff.mean(0)
    vd, vw = d[1] - d[0], w[1] - w[0]
    dth = np.arctan2(vd[1], vd[0]) - np.arctan2(vw[1], vw[0])
    return np.array([dx, dy, dth])

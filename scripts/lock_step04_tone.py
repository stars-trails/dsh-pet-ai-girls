"""Fast, exact monotonic quantile-LUT tone lock from step03 (2160x1215) -> step04 (640x360 VP9-Alpha).

Matches each frame's [p5, p20, p50, p85] luminance/channel quantiles on opaque low/mid-sat
character pixels back to Frame 0, bringing f0 -> fLast brightness & contrast delta to ~0.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN")
V3_DIR = ROOT / "v3"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
THUMB_W = 640
THUMB_H = 360
THUMB_FPS = 24
THUMB_CRF = 26


def rgb_to_yuv420(frame: np.ndarray, w: int, h: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = frame[..., 0].astype(np.float32)
    g = frame[..., 1].astype(np.float32)
    b = frame[..., 2].astype(np.float32)
    y = np.clip(16 + 0.257 * r + 0.504 * g + 0.098 * b, 16, 235).astype(np.uint8)
    u = np.clip(128 - 0.148 * r - 0.291 * g + 0.439 * b, 16, 240)
    v = np.clip(128 + 0.439 * r - 0.368 * g - 0.071 * b, 16, 240)
    u = u.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3)).astype(np.uint8)
    v = v.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3)).astype(np.uint8)
    return y, u, v


def process_clip(stem: str) -> None:
    s3 = V3_DIR / "step03" / f"{stem}.webm"
    s4 = V3_DIR / "step04" / f"{stem}.webm"

    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(s3),
        "-vf", f"scale={THUMB_W}:{THUMB_H}:flags=lanczos",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = THUMB_W * THUMB_H * 4
    n = len(raw) // frame_size
    arr = np.frombuffer(raw, np.uint8).reshape(n, THUMB_H, THUMB_W, 4)

    pcts = [5, 18, 45, 75, 92]
    qs = np.zeros((n, 3, len(pcts)), dtype=np.float64)

    for i in range(n):
        rgb = arr[i, :, :, :3]
        a = arr[i, :, :, 3]
        mx = rgb.max(axis=2).astype(np.float32)
        mn = rgb.min(axis=2).astype(np.float32)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1.0), 0.0)
        mask = (a > 220) & (sat < 0.42)
        if mask.sum() < 400:
            mask = a > 180
        px = rgb[mask]
        for c in range(3):
            qs[i, c] = np.percentile(px[:, c], pcts)

    ref = qs[0].copy()  # exact Frame 0 target quantiles
    # Smooth measured quantiles temporally so no single-frame jitter
    qs_sm = qs.copy()
    for c in range(3):
        for k in range(len(pcts)):
            qs_sm[:, c, k] = ndimage.gaussian_filter1d(qs[:, c, k], sigma=3.0, mode="nearest")
    # Keep f0 pinned smoothly
    ramp = np.minimum(1.0, np.arange(n) / 3.0)[:, None, None]
    qs_eff = ref[None, :, :] + (qs_sm - ref[None, :, :]) * ramp

    # Couple channels slightly toward luminance shift to prevent any hue drift from props
    lum_src = qs_eff.mean(axis=1, keepdims=True)
    lum_ref = ref.mean(axis=0, keepdims=True)[None, :, :]
    lum_delta = lum_src - lum_ref
    chan_delta = qs_eff - ref[None, :, :]
    chan_delta = np.clip(chan_delta, lum_delta - 6.0, lum_delta + 6.0)
    qs_eff = ref[None, :, :] + chan_delta

    p_out = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{THUMB_W}x{THUMB_H}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(THUMB_CRF), "-b:v", "0",
         "-auto-alt-ref", "0", "-row-mt", "1", "-r", str(THUMB_FPS), "-an",
         str(s4)],
        stdin=subprocess.PIPE,
    )

    xs_grid = np.arange(256, dtype=np.float64)
    for i in range(n):
        rgb = arr[i, :, :, :3].copy()
        alpha = arr[i, :, :, 3]
        for c in range(3):
            xp = np.concatenate([[0.0], qs_eff[i, c], [255.0]])
            fp = np.concatenate([[0.0], ref[c], [255.0]])
            # Ensure strictly non-decreasing knots
            for k in range(1, len(xp)):
                if xp[k] <= xp[k - 1]:
                    xp[k] = xp[k - 1] + 0.5
            lut = np.clip(np.round(np.interp(xs_grid, xp, fp)), 0, 255).astype(np.uint8)
            rgb[..., c] = lut[rgb[..., c]]
        y, u, v = rgb_to_yuv420(rgb, THUMB_W, THUMB_H)
        p_out.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + alpha.tobytes())

    p_out.stdin.close()
    rc = p_out.wait()
    if rc != 0:
        raise RuntimeError(f"encode failed rc={rc} for {stem}")

    # Verify f0 vs fLast directly from encoded output
    raw_v = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(s4),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    nv = len(raw_v) // frame_size
    av = np.frombuffer(raw_v, np.uint8).reshape(nv, THUMB_H, THUMB_W, 4)
    a0, al = av[0, :, :, 3] > 200, av[-1, :, :, 3] > 200
    m0, ml = av[0, :, :, :3][a0].mean(), av[-1, :, :, :3][al].mean()
    p5_0 = np.percentile(av[0, :, :, :3][a0], 5)
    p5_l = np.percentile(av[-1, :, :, :3][al], 5)
    print(f"{stem:16s} rgb={m0:.1f}->{ml:.1f} (delta={ml-m0:+.1f})  p5={p5_0:.1f}->{p5_l:.1f}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    stems = args.names if args.names else sorted(p.stem for p in (V3_DIR / "step03").glob("*.webm") if p.stem != "drag")
    for s in stems:
        process_clip(s)
    print("LOCKED ALL!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

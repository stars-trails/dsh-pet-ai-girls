"""Re-encode all 19 Claude step03 -> step04 WebMs with exact quantile tone-lock + Grade A (Soft Lift)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN")
CLAUDE_DIR = ROOT / "claude"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
THUMB_W, THUMB_H, THUMB_FPS, THUMB_CRF = 640, 360, 24, 26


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


def apply_grade_a(rgb_u8: np.ndarray) -> np.ndarray:
    """Grade A: Soft Lift (gamma=0.90, gain=1.04, sat=1.06) + subtle G-channel warm-apricot restore (+1.8%)."""
    rgb = rgb_u8.astype(np.float32) / 255.0
    rgb = np.clip((rgb ** 0.90) * 1.04, 0.0, 1.0)
    # Restore tiny green-channel loss from despill so terracotta hair stays sunny apricot instead of dark reddish
    rgb[..., 1] = np.clip(rgb[..., 1] * 1.018, 0.0, 1.0)
    lum = 0.299 * rgb[..., 0:1] + 0.587 * rgb[..., 1:2] + 0.114 * rgb[..., 2:3]
    rgb = np.clip(lum + (rgb - lum) * 1.06, 0.0, 1.0)
    return np.round(rgb * 255.0).astype(np.uint8)


def process_one(stem: str) -> None:
    s3 = CLAUDE_DIR / "step03" / f"{stem}.webm"
    s4 = CLAUDE_DIR / "step04" / f"{stem}.webm"

    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(s3),
        "-vf", f"scale={THUMB_W}:{THUMB_H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = THUMB_W * THUMB_H * 4
    n = len(raw) // frame_size
    arr = np.frombuffer(raw, np.uint8).reshape(n, THUMB_H, THUMB_W, 4)

    pcts = [5, 18, 45, 75, 92]
    qs = np.zeros((n, 3, len(pcts)), dtype=np.float64)
    for i in range(n):
        rgb = arr[i, :, :, :3]
        a = arr[i, :, :, 3]
        mask = a > 220
        if mask.sum() < 400:
            mask = a > 180
        px = rgb[mask]
        for c in range(3):
            qs[i, c] = np.percentile(px[:, c], pcts)

    ref = qs[0].copy()
    qs_sm = qs.copy()
    for c in range(3):
        for k in range(len(pcts)):
            qs_sm[:, c, k] = ndimage.gaussian_filter1d(qs[:, c, k], sigma=3.0, mode="nearest")
    ramp = np.minimum(1.0, np.arange(n) / 3.0)[:, None, None]
    qs_eff = ref[None, :, :] + (qs_sm - ref[None, :, :]) * ramp
    lum_delta = qs_eff.mean(axis=1, keepdims=True) - ref.mean(axis=0, keepdims=True)[None, :, :]
    chan_delta = np.clip(qs_eff - ref[None, :, :], lum_delta - 6.0, lum_delta + 6.0)
    qs_eff = ref[None, :, :] + chan_delta

    p_out = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{THUMB_W}x{THUMB_H}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(THUMB_CRF), "-b:v", "0",
         "-auto-alt-ref", "0", "-row-mt", "1", "-r", str(THUMB_FPS), "-an", str(s4)],
        stdin=subprocess.PIPE,
    )
    xs_grid = np.arange(256, dtype=np.float64)
    for i in range(n):
        rgb = arr[i, :, :, :3].copy()
        alpha = arr[i, :, :, 3]
        for c in range(3):
            xp = np.concatenate([[0.0], qs_eff[i, c], [255.0]])
            fp = np.concatenate([[0.0], ref[c], [255.0]])
            for k in range(1, len(xp)):
                if xp[k] <= xp[k - 1]:
                    xp[k] = xp[k - 1] + 0.5
            lut = np.clip(np.round(np.interp(xs_grid, xp, fp)), 0, 255).astype(np.uint8)
            rgb[..., c] = lut[rgb[..., c]]
        rgb = apply_grade_a(rgb)
        y, u, v = rgb_to_yuv420(rgb, THUMB_W, THUMB_H)
        p_out.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + alpha.tobytes())
    p_out.stdin.close()
    if p_out.wait() != 0:
        raise RuntimeError(f"encode failed for {stem}")

    # Verify brightness parity
    raw_v = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(s4),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    nv = len(raw_v) // frame_size
    av = np.frombuffer(raw_v, np.uint8).reshape(nv, THUMB_H, THUMB_W, 4)
    a0, al = av[0, :, :, 3] > 200, av[-1, :, :, 3] > 200
    m0, ml = av[0, :, :, :3][a0].mean(), av[-1, :, :, :3][al].mean()
    print(f"{stem:16s} lum={m0:5.1f}->{ml:5.1f} (d={ml-m0:+4.1f})", flush=True)


def main() -> int:
    stems = sorted(p.stem for p in (CLAUDE_DIR / "step03").glob("*.webm"))
    for s in stems:
        process_one(s)
    print("ALL 19 REGRADED TO GRADE A!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

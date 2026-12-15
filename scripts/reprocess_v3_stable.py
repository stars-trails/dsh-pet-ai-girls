"""Re-process v3 raw green-screen MP4s into stabilized, flicker-free VP9-Alpha WebMs.

Adds a smooth per-frame temporal tone-curve stabilizer (black-point + gamma + subtle
per-channel balance anchored to Frame 0 on low-saturation foreground pixels) to eliminate
Wan 2.2 4-step LightX2V LoRA's progressive shadow wash-out / exposure drift (+12 RGB
from f0 -> f80) that caused visible brightness flashes on animation transitions.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN")
V3_DIR = ROOT / "v3"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
FFPROBE = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffprobe.exe")

# HSV chroma key parameters (tuned for #00FF00 green screen + white/lavender anime character)
GREEN_HUE_MIN = 72.0
GREEN_HUE_MAX = 165.0
HUE_FEATHER = 8.0
SAT_MIN = 0.20
VAL_MIN = 0.18

# Normalize canvas (matching dsh-pet normalize_step03.py)
CANVAS_W = 2160
CANVAS_H = 1215
TARGET_HEIGHT = 900
FEET_Y = CANVAS_H - 100  # 1115

# Final playback thumb (640x360 VP9-Alpha, crisp anime lineart)
THUMB_W = 640
THUMB_H = 360
THUMB_FPS = 24
THUMB_CRF = 26


def probe_video(video: Path) -> tuple[int, int, float]:
    cmd = [
        FFPROBE, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "json", str(video),
    ]
    out = subprocess.check_output(cmd, text=True, encoding="utf-8")
    info = json.loads(out)["streams"][0]
    w, h = int(info["width"]), int(info["height"])
    num, den = info["r_frame_rate"].split("/")
    fps = float(num) / float(den) if float(den) else 24.0
    return w, h, fps


def read_exact(stream, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = stream.read(n - len(buf))
        if not chunk:
            break
        buf += chunk
    return buf


def rgb_to_hsv(frame: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r = frame[..., 0].astype(np.float32) / 255.0
    g = frame[..., 1].astype(np.float32) / 255.0
    b = frame[..., 2].astype(np.float32) / 255.0
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    delta = mx - mn
    nz = delta > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        safe_d = np.where(nz, delta, 1.0)
        hr = 60.0 * (((g - b) / safe_d) % 6.0)
        hg = 60.0 * (((b - r) / safe_d) + 2.0)
        hb = 60.0 * (((r - g) / safe_d) + 4.0)
    hue = np.where((mx == r) & nz, hr, np.where((mx == g) & nz, hg, np.where((mx == b) & nz, hb, 0.0)))
    sat = np.where(mx > 0, delta / np.maximum(mx, 1e-6), 0.0)
    return hue, sat, mx


def despill_green(frame: np.ndarray, alpha_f: np.ndarray) -> np.ndarray:
    out = frame.astype(np.float32).copy()
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    max_rb = np.maximum(r, b)
    excess_g = np.maximum(0.0, g - max_rb)
    edge_zone = (alpha_f < 0.99) | (excess_g > 15.0)
    new_g = np.where(edge_zone, g - excess_g * 0.92, g)
    out[..., 1] = np.clip(new_g, 0, 255)
    return out.astype(np.uint8)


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


def fit_black_gamma(src_q: np.ndarray, ref_q: np.ndarray) -> tuple[float, float]:
    """Fit y = clip(((x - b) / (255 - b))^gamma * 255) mapping src_q -> ref_q."""
    weights = np.array([1.2, 1.5, 1.3, 0.8], dtype=np.float64)
    # Coarse grid search (fast & globally optimal on 2D bounded domain)
    bs = np.linspace(-6.0, 28.0, 35)
    gs = np.linspace(0.90, 1.40, 26)
    best_err = 1e18
    best_b, best_g = 0.0, 1.0
    for b in bs:
        u = np.clip((src_q - b) / (255.0 - b), 1e-6, 1.0)
        # Vectorized across all gs
        preds = (u[None, :] ** gs[:, None]) * 255.0
        errs = ((preds - ref_q[None, :]) ** 2 * weights[None, :]).sum(axis=1)
        idx = int(np.argmin(errs))
        if errs[idx] < best_err:
            best_err = float(errs[idx])
            best_b = float(b)
            best_g = float(gs[idx])
    # Fine grid refinement around best
    bs2 = np.linspace(max(-6.0, best_b - 1.2), min(28.0, best_b + 1.2), 13)
    gs2 = np.linspace(max(0.90, best_g - 0.03), min(1.40, best_g + 0.03), 13)
    for b in bs2:
        u = np.clip((src_q - b) / (255.0 - b), 1e-6, 1.0)
        preds = (u[None, :] ** gs2[:, None]) * 255.0
        errs = ((preds - ref_q[None, :]) ** 2 * weights[None, :]).sum(axis=1)
        idx = int(np.argmin(errs))
        if errs[idx] < best_err:
            best_err = float(errs[idx])
            best_b = float(b)
            best_g = float(gs2[idx])
    return best_b, best_g


def build_tone_lut(b: float, g: float) -> np.ndarray:
    x = np.arange(256, dtype=np.float64)
    u = np.clip((x - b) / max(1.0, 255.0 - b), 0.0, 1.0)
    y = np.clip((u ** g) * 255.0, 0.0, 255.0)
    return np.round(y).astype(np.uint8)


def chroma_key_and_stabilize(src: Path, dst: Path, ref_quantiles: np.ndarray | None = None) -> tuple[int, int, float, np.ndarray]:
    w, h, fps = probe_video(src)
    w2, h2 = (w // 2) * 2, (h // 2) * 2

    raw = subprocess.check_output(
        [FFMPEG, "-loglevel", "error", "-i", str(src),
         "-vf", f"scale={w2}:{h2}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    )
    frame_size = w2 * h2 * 3
    n_frames = len(raw) // frame_size
    frames_rgb = np.frombuffer(raw, np.uint8).reshape(n_frames, h2, w2, 3)

    lo = GREEN_HUE_MIN - HUE_FEATHER
    hi = GREEN_HUE_MAX + HUE_FEATHER

    clean_frames: list[np.ndarray] = []
    alpha_frames: list[np.ndarray] = []
    per_frame_q = np.zeros((n_frames, 3, 4), dtype=np.float64)

    pcts = [5, 20, 50, 85]

    for i in range(n_frames):
        frame = frames_rgb[i]
        hue, sat, val = rgb_to_hsv(frame)

        in_hue = np.clip((hue - lo) / HUE_FEATHER, 0.0, 1.0) * np.clip((hi - hue) / HUE_FEATHER, 0.0, 1.0)
        sat_ramp = np.clip((sat - (SAT_MIN - 0.06)) / 0.12, 0.0, 1.0)
        val_ok = (val >= VAL_MIN).astype(np.float32)

        green_score = in_hue * sat_ramp * val_ok
        alpha_f = 1.0 - green_score

        hard_fg = alpha_f > 0.5
        hard_fg = ndimage.binary_opening(hard_fg, iterations=1)
        alpha_f = np.where(hard_fg | (alpha_f > 0.08), alpha_f, 0.0)

        clean_rgb = despill_green(frame, alpha_f)
        alpha_u8 = np.clip(alpha_f * 255.0, 0, 255).astype(np.uint8)

        # Measure tone quantiles on character pixels (opaque & low/med saturation so yellow gold coins etc. don't skew)
        char_mask = (alpha_f > 0.95) & (sat < 0.45)
        if char_mask.sum() < 500:
            char_mask = alpha_f > 0.85
        px = clean_rgb[char_mask]
        for c in range(3):
            per_frame_q[i, c] = np.percentile(px[:, c], pcts)

        clean_frames.append(clean_rgb)
        alpha_frames.append(alpha_u8)

    # Anchor target is Frame 0 of this clip (or canonical ref_quantiles if provided for matching)
    anchor_q = per_frame_q[0] if ref_quantiles is None else ref_quantiles

    # Fit smooth per-channel (b, gamma) curves with tight cross-channel coupling so no hue tint shifts
    bs = np.zeros((n_frames, 3), dtype=np.float64)
    gs = np.ones((n_frames, 3), dtype=np.float64)
    for i in range(n_frames):
        # First fit luminance-averaged curve
        lum_src = per_frame_q[i].mean(axis=0)
        lum_ref = anchor_q.mean(axis=0)
        b_lum, g_lum = fit_black_gamma(lum_src, lum_ref)
        for c in range(3):
            bc, gc = fit_black_gamma(per_frame_q[i, c], anchor_q[c])
            # Clamp channel deviation tightly around luminance curve (prevents prop-induced color cast)
            bs[i, c] = float(np.clip(bc, b_lum - 5.0, b_lum + 5.0))
            gs[i, c] = float(np.clip(gc, g_lum - 0.06, g_lum + 0.06))

    # Pin Frame 0 smoothly when matching own f0, then apply temporal Gaussian smoothing
    if ref_quantiles is None:
        bs[0, :] = 0.0
        gs[0, :] = 1.0
    for c in range(3):
        bs[:, c] = ndimage.gaussian_filter1d(bs[:, c], sigma=2.5, mode="nearest")
        gs[:, c] = ndimage.gaussian_filter1d(gs[:, c], sigma=2.5, mode="nearest")
    if ref_quantiles is None:
        # Ramp smoothly from exact 0/1 at f0 over first 3 frames
        ramp = np.minimum(1.0, np.arange(n_frames) / 3.0)[:, None]
        bs = bs * ramp
        gs = 1.0 + (gs - 1.0) * ramp

    p2 = subprocess.Popen(
        [FFMPEG, "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{w2}x{h2}", "-r", f"{fps:.4f}", "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "22", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", str(dst)],
        stdin=subprocess.PIPE,
    )

    for i in range(n_frames):
        rgb = clean_frames[i].copy()
        for c in range(3):
            lut = build_tone_lut(bs[i, c], gs[i, c])
            rgb[..., c] = lut[rgb[..., c]]
        y, u, v = rgb_to_yuv420(rgb, w2, h2)
        p2.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + alpha_frames[i].tobytes())

    p2.stdin.close()
    rc = p2.wait()
    if rc != 0:
        raise RuntimeError(f"chroma_key_and_stabilize failed rc={rc} for {src.name}")
    print(f"      tone-stabilized {src.name}: b_end={bs[-1].mean():.1f}, g_end={gs[-1].mean():.2f}", flush=True)
    return w2, h2, fps, per_frame_q[0]


def normalize_and_encode_thumb(
    step02_webm: Path,
    step03_webm: Path,
    step04_webm: Path,
    tx: dict,
) -> None:
    fc = (
        f"color=c=black@0:s={CANVAS_W}x{CANVAS_H}:r={THUMB_FPS}[bg];"
        f"[0:v]fps={THUMB_FPS},scale={tx['scaled_w']}:{tx['scaled_h']}:flags=lanczos[sc];"
        f"[bg][sc]overlay={tx['overlay_x']:.1f}:{tx['overlay_y']:.1f}:shortest=1,format=yuva420p[v]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-c:v", "libvpx-vp9", "-i", str(step02_webm),
         "-filter_complex", fc, "-map", "[v]",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an",
         str(step03_webm)],
        check=True,
    )
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-c:v", "libvpx-vp9", "-i", str(step03_webm),
         "-vf", f"scale={THUMB_W}:{THUMB_H}:flags=lanczos,format=yuva420p",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(THUMB_CRF), "-b:v", "0",
         "-auto-alt-ref", "0", "-row-mt", "1", "-r", str(THUMB_FPS), "-an",
         str(step04_webm)],
        check=True,
    )


def make_preview_sheet(webm_path: Path, out_png: Path, num_frames: int = 8) -> None:
    w, h, _ = probe_video(webm_path)
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(webm_path),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = w * h * 4
    total = len(raw) // frame_size
    if total == 0:
        return
    indices = np.linspace(0, total - 1, min(num_frames, total), dtype=int)
    cols = 4
    rows = (len(indices) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), (32, 34, 42))
    yy, xx = np.mgrid[0:h, 0:w]
    chk = (((xx // 16) + (yy // 16)) % 2 == 0)
    bg = np.where(chk[..., None], np.array([42, 46, 56], np.uint8), np.array([30, 33, 41], np.uint8))
    for i, idx in enumerate(indices):
        arr = np.frombuffer(raw[idx * frame_size:(idx + 1) * frame_size], np.uint8).reshape(h, w, 4)
        a = arr[..., 3:4].astype(np.float32) / 255.0
        comp = (arr[..., :3].astype(np.float32) * a + bg.astype(np.float32) * (1.0 - a)).astype(np.uint8)
        tile = Image.fromarray(comp)
        r, c = divmod(i, cols)
        sheet.paste(tile, (c * w, r * h))
    sheet.save(out_png, "PNG")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", help="Optional clip stems (without .mp4) to process; omit for all v3 clips")
    args = parser.parse_args()

    tx_path = V3_DIR / "step03" / "canonical_transform.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8"))

    video_dir = V3_DIR / "video"
    step02_dir = V3_DIR / "step02"
    step03_dir = V3_DIR / "step03"
    step04_dir = V3_DIR / "step04"
    preview_dir = V3_DIR / "previews"
    for d in (step02_dir, step03_dir, step04_dir, preview_dir):
        d.mkdir(parents=True, exist_ok=True)

    if args.names:
        targets = [video_dir / f"{n}.mp4" for n in args.names]
    else:
        targets = sorted(p for p in video_dir.glob("*.mp4") if not p.stem.endswith("_old_tpose"))

    for idx, src in enumerate(targets, 1):
        stem = src.stem
        print(f"[{idx}/{len(targets)}] Processing {stem} ...", flush=True)
        s2 = step02_dir / f"{stem}.webm"
        s3 = step03_dir / f"{stem}.webm"
        s4 = step04_dir / f"{stem}.webm"
        pv = preview_dir / f"{stem}_preview.png"
        chroma_key_and_stabilize(src, s2)
        normalize_and_encode_thumb(s2, s3, s4, tx)
        make_preview_sheet(s4, pv, num_frames=(12 if stem == "drag" else 8))
    print("ALL DONE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

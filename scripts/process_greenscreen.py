"""GPT Dragon Girl dsh-pet Green-Screen -> Transparent Normalized WebM Pipeline.

Supports canonical standing-reference transform (--ref-meta) so ALL clips
(including sitting/sleeping/floating/dragging) share the EXACT SAME scale and
ground line with zero pop or jitter on transitions.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN")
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
    """Suppress green spill on semi-transparent edge pixels (critical for white hair/dress)."""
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


def chroma_key_video(src: Path, dst: Path) -> tuple[int, int, float]:
    w, h, fps = probe_video(src)
    w2, h2 = (w // 2) * 2, (h // 2) * 2

    p1 = subprocess.Popen(
        [FFMPEG, "-loglevel", "error", "-i", str(src),
         "-vf", f"scale={w2}:{h2}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE,
    )
    p2 = subprocess.Popen(
        [FFMPEG, "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "yuva420p", "-s", f"{w2}x{h2}", "-r", f"{fps:.4f}", "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "22", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", str(dst)],
        stdin=subprocess.PIPE,
    )

    frame_size = w2 * h2 * 3
    lo = GREEN_HUE_MIN - HUE_FEATHER
    hi = GREEN_HUE_MAX + HUE_FEATHER

    while True:
        buf = read_exact(p1.stdout, frame_size)
        if len(buf) < frame_size:
            break
        frame = np.frombuffer(buf, np.uint8).reshape(h2, w2, 3)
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

        y, u, v = rgb_to_yuv420(clean_rgb, w2, h2)
        p2.stdin.write(y.tobytes() + u.tobytes() + v.tobytes() + alpha_u8.tobytes())

    p1.stdout.close()
    p2.stdin.close()
    rc = p1.wait() + p2.wait()
    if rc != 0:
        raise RuntimeError(f"chroma_key failed rc={rc} for {src.name}")
    return w2, h2, fps


def read_alpha_frames(video: Path, w: int, h: int, seek: float | None = None, frames: int = 5) -> list[np.ndarray]:
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9"]
    if seek is not None:
        cmd += ["-sseof", str(seek)]
    cmd += ["-i", str(video), "-frames:v", str(frames), "-f", "rawvideo", "-pix_fmt", "rgba", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    frame_size = w * h * 4
    out = []
    while True:
        buf = read_exact(p.stdout, frame_size)
        if len(buf) < frame_size:
            break
        out.append(np.frombuffer(buf, np.uint8).reshape(h, w, 4)[..., 3])
    p.stdout.close()
    p.wait()
    return out


def measure_standing_transform(step02_webm: Path, src_w: int, src_h: int) -> dict:
    alphas = read_alpha_frames(step02_webm, src_w, src_h, frames=5) + read_alpha_frames(step02_webm, src_w, src_h, seek=-0.25, frames=5)
    med_xs, heights, max_ys = [], [], []
    for a in alphas:
        ys, xs = np.where(a > 20)
        if len(xs) == 0:
            continue
        med_xs.append(float(np.median(xs)))
        heights.append(int(ys.max() - ys.min() + 1))
        max_ys.append(int(ys.max()))
    if not med_xs:
        raise RuntimeError(f"No opaque pixels found in {step02_webm.name}")

    height = sum(heights) / len(heights)
    max_y = sum(max_ys) / len(max_ys)
    center_x = sum(med_xs) / len(med_xs)
    scale = TARGET_HEIGHT / height
    return {
        "src_w": src_w,
        "src_h": src_h,
        "height": round(height, 2),
        "max_y": round(max_y, 2),
        "center_x": round(center_x, 2),
        "scale": round(scale, 6),
        "scaled_w": int(src_w * scale) // 2 * 2,
        "scaled_h": int(src_h * scale) // 2 * 2,
        "overlay_x": round(CANVAS_W / 2 - center_x * scale, 2),
        "overlay_y": round(FEET_Y - max_y * scale, 2),
    }


def normalize_and_encode_thumb(
    step02_webm: Path,
    step03_webm: Path,
    step04_webm: Path,
    src_w: int,
    src_h: int,
    locked_transform: dict | None = None,
) -> dict:
    if locked_transform is not None and locked_transform["src_w"] == src_w and locked_transform["src_h"] == src_h:
        tx = locked_transform
    else:
        tx = measure_standing_transform(step02_webm, src_w, src_h)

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
    return tx


def make_preview_sheet(webm_path: Path, out_png: Path, num_frames: int = 8) -> None:
    w, h, _ = probe_video(webm_path)
    cmd = [
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(webm_path),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ]
    raw = subprocess.check_output(cmd)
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


def process_one(src_mp4: Path, locked_transform: dict | None = None, save_ref_meta: Path | None = None) -> dict:
    step02_dir = ROOT / "step02"
    step03_dir = ROOT / "step03"
    step04_dir = ROOT / "step04"
    preview_dir = ROOT / "previews"
    for d in (step02_dir, step03_dir, step04_dir, preview_dir):
        d.mkdir(parents=True, exist_ok=True)

    stem = src_mp4.stem
    s2 = step02_dir / f"{stem}.webm"
    s3 = step03_dir / f"{stem}.webm"
    s4 = step04_dir / f"{stem}.webm"
    pv = preview_dir / f"{stem}_preview.png"

    print(f"[1/3] Chroma-keying {src_mp4.name} ...", flush=True)
    w, h, fps = chroma_key_video(src_mp4, s2)
    print(f"      -> {s2.name} ({w}x{h} @ {fps:.1f}fps, {s2.stat().st_size/1e6:.2f} MB)", flush=True)

    print(f"[2/3] Normalizing & encoding 640x360 VP9-alpha thumb (locked={locked_transform is not None}) ...", flush=True)
    tx = normalize_and_encode_thumb(s2, s3, s4, w, h, locked_transform=locked_transform)
    if save_ref_meta is not None:
        save_ref_meta.write_text(json.dumps(tx, indent=2), encoding="utf-8")
    print(f"      -> {s4.name} ({s4.stat().st_size/1e6:.2f} MB, scale={tx['scale']})", flush=True)

    print(f"[3/3] Rendering preview contact sheet ...", flush=True)
    make_preview_sheet(s4, pv)
    print(f"      -> {pv}", flush=True)
    return tx


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("videos", nargs="*", help="Specific mp4 paths")
    parser.add_argument("--ref-meta", default=str(ROOT / "step03" / "canonical_transform.json"))
    parser.add_argument("--write-ref", action="store_true", help="Measure and save canonical transform from first video")
    args = parser.parse_args()

    ref_path = Path(args.ref_meta)
    locked = None
    if not args.write_ref and ref_path.exists():
        locked = json.loads(ref_path.read_text(encoding="utf-8"))

    targets = [Path(v) for v in args.videos] if args.videos else sorted((ROOT / "video").glob("*.mp4"))
    if not targets:
        print("No input mp4 videos found.")
        return 1
    for i, t in enumerate(targets):
        tx = process_one(t, locked_transform=locked, save_ref_meta=(ref_path if args.write_ref and i == 0 else None))
        if args.write_ref and i == 0:
            locked = tx
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

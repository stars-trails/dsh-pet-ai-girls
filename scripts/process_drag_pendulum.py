"""Process v3 drag.mp4 with chroma-key + temporal tone stabilization + collar-pivot pendulum dangle physics.

Combines Wan 2.2 AI limb/wing/hair/face acting with silky-smooth 2D collar-pivot
pendulum swing & upward lift on the 2160x1215 transparent canvas so she truly feels
picked up by the back of her collar and never snaps back to standing in mid-air.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reprocess_v3_stable as rps

ROOT = Path(r"D:\ElseProj\WAN")
V3_DIR = ROOT / "v3"
FFMPEG = rps.FFMPEG
CANVAS_W = rps.CANVAS_W
CANVAS_H = rps.CANVAS_H
THUMB_W = rps.THUMB_W
THUMB_H = rps.THUMB_H
THUMB_FPS = rps.THUMB_FPS
THUMB_CRF = rps.THUMB_CRF


def render_pendulum_drag(step02_webm: Path, step03_webm: Path, step04_webm: Path, tx: dict) -> None:
    # First resample step02 to 24fps RGBA at scaled size (tx['scaled_w'], tx['scaled_h'])
    sc_w, sc_h = int(tx["scaled_w"]), int(tx["scaled_h"])
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(step02_webm),
        "-vf", f"fps={THUMB_FPS},scale={sc_w}:{sc_h}:flags=lanczos",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    frame_size = sc_w * sc_h * 4
    src_n = len(raw) // frame_size
    if src_n == 0:
        raise RuntimeError("No frames decoded from step02 drag.webm")

    # Build a smooth 10.0s (240 frames @ 24fps) timeline:
    # - Play forward 0 -> src_n-1 with gentle ease-out near the turnaround
    # - Smoothly reverse along the suspended dangling portion (no standing return!)
    target_n = int(round(10.0 * THUMB_FPS))  # 240 frames = 10.00s
    if target_n <= src_n:
        timeline = list(range(target_n))
    else:
        turn_pad = 8  # soft deceleration/acceleration frames around turnaround
        fwd_end = src_n - 1
        # Forward segment up to fwd_end - turn_pad
        fwd_linear = list(range(0, fwd_end - turn_pad))
        # Smooth cosine turnaround arc reaching fwd_end and heading back
        arc_len = turn_pad * 2 + 1
        arc = [
            int(round((fwd_end - turn_pad) + turn_pad * math.sin(math.pi * k / (arc_len - 1))))
            for k in range(arc_len)
        ]
        need_rev = target_n - len(fwd_linear) - len(arc)
        # Reverse linearly back into the suspended dangling zone (staying well above frame 32 = 1.33s)
        rev_start = fwd_end - turn_pad - 1
        rev_end = max(36, rev_start - need_rev + 1)
        rev = [
            int(round(rev_start + (rev_end - rev_start) * (k / max(1, need_rev - 1))))
            for k in range(need_rev)
        ]
        timeline = fwd_linear + arc + rev
    n_frames = len(timeline)
    print(f"      timeline: {src_n} src frames -> {n_frames} frames ({n_frames / THUMB_FPS:.2f}s)", flush=True)

    ox = int(round(tx["overlay_x"]))
    oy = int(round(tx["overlay_y"]))

    # Collar/scruff pivot on the 2160x1215 canvas (graceful, ethereal slower sway for cool fairy demeanor)
    pivot_x = CANVAS_W / 2.0
    pivot_y = 430.0
    max_lift_px = 58.0  # lifts her serenely off the ground line

    p3 = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{CANVAS_W}x{CANVAS_H}", "-r", str(THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an",
         str(step03_webm)],
        stdin=subprocess.PIPE,
    )

    for i, src_idx in enumerate(timeline):
        t = i / float(THUMB_FPS)  # seconds (0.0 -> 10.0)
        # Smooth, composed ease-in over first 0.45s
        ease = 1.0 - math.exp(- (t / 0.28) ** 2)
        # Graceful fairy pendulum across full 10s: ~2.2s period, stays alive at ~5 deg all the way to 10s
        omega = 2.0 * math.pi / 2.20
        amp = 4.6 + 3.4 * math.exp(-t / 6.5)
        angle_deg = ease * amp * math.sin(omega * t)
        # Soft floating lift without jarring bounce
        bob = 6.0 * (1.0 - math.cos(2.0 * omega * t)) * 0.5
        lift_y = ease * (max_lift_px + bob)

        arr = np.frombuffer(raw[src_idx * frame_size:(src_idx + 1) * frame_size], np.uint8).reshape(sc_h, sc_w, 4)
        src_img = Image.fromarray(arr, mode="RGBA")

        canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        canvas.paste(src_img, (ox, int(round(oy - lift_y))))

        if abs(angle_deg) > 0.05:
            # Rotate around collar pivot (shifted upward with lift_y)
            canvas = canvas.rotate(
                angle_deg,
                resample=Image.BICUBIC,
                expand=False,
                center=(pivot_x, pivot_y - lift_y),
            )

        p3.stdin.write(canvas.tobytes())

    p3.stdin.close()
    rc = p3.wait()
    if rc != 0:
        raise RuntimeError(f"step03 pendulum encode failed rc={rc}")

    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-c:v", "libvpx-vp9", "-i", str(step03_webm),
         "-vf", f"scale={THUMB_W}:{THUMB_H}:flags=lanczos,format=yuva420p",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", str(THUMB_CRF), "-b:v", "0",
         "-auto-alt-ref", "0", "-row-mt", "1", "-r", str(THUMB_FPS), "-an",
         str(step04_webm)],
        check=True,
    )


def main() -> int:
    tx = json.loads((V3_DIR / "step03" / "canonical_transform.json").read_text(encoding="utf-8"))
    src = V3_DIR / "video" / "drag.mp4"
    s2 = V3_DIR / "step02" / "drag.webm"
    s3 = V3_DIR / "step03" / "drag.webm"
    s4 = V3_DIR / "step04" / "drag.webm"
    pv = V3_DIR / "previews" / "drag_preview.png"

    print("[1/3] Chroma-keying & tone-stabilizing drag.mp4 ...", flush=True)
    rps.chroma_key_and_stabilize(src, s2)
    print("[2/3] Applying collar-pivot pendulum physics & encoding WebM ...", flush=True)
    render_pendulum_drag(s2, s3, s4, tx)
    print("[3/3] Rendering 12-frame preview sheet ...", flush=True)
    rps.make_preview_sheet(s4, pv, num_frames=12)
    print(f"DONE -> {s4} ({s4.stat().st_size / 1e3:.1f} KB)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

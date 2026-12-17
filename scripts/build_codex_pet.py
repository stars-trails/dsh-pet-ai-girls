"""Convert GPT Dragon Girl v3 transparent WebMs into an OpenAI Codex Desktop Pet (v2 spritesheet).

Spec (Codex Pets v2):
- Manifest: pet.json (id, displayName, description, spriteVersionNumber=2, spritesheetPath="spritesheet.webp")
- Atlas: 1536 x 2288 px (8 columns x 11 rows, each cell 192 x 208 px, RGBA WebP)
  Row 0: idle (6 frames, cols 0-5)
  Row 1: running-right (8 frames, cols 0-7)
  Row 2: running-left (8 frames, cols 0-7)
  Row 3: waving (4 frames, cols 0-3)
  Row 4: jumping / happy (5 frames, cols 0-4)
  Row 5: failed / error (8 frames, cols 0-7)
  Row 6: waiting / needs input (6 frames, cols 0-5)
  Row 7: running / working (6 frames, cols 0-5)
  Row 8: review / inspecting (6 frames, cols 0-5)
  Row 9-10: look-directions (16 clockwise frames from 0 deg = up through 337.5 deg)
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"D:\ElseProj\WAN")
V3_STEP04 = ROOT / "v3" / "step04"
OUT_DIR = ROOT / "v3" / "codex_pet"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")

CELL_W = 192
CELL_H = 208
COLS = 8
ROWS = 11
SHEET_W = CELL_W * COLS  # 1536
SHEET_H = CELL_H * ROWS  # 2288

# Source WebMs are 640x360 with canonical standing bounding box:
# y in [64, 330] (height ~266), centered around x ~320.
SRC_W = 640
SRC_H = 360


def decode_webm_rgba(name: str) -> np.ndarray:
    path = V3_STEP04 / f"{name}.webm"
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error",
        "-c:v", "libvpx-vp9", "-i", str(path),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    n = len(raw) // (SRC_W * SRC_H * 4)
    return np.frombuffer(raw, np.uint8).reshape(n, SRC_H, SRC_W, 4)


def measure_canonical_box(idle_frames: np.ndarray) -> tuple[float, float, float]:
    """Return (center_x, feet_y, char_h) from idle frame 0."""
    a = idle_frames[0, :, :, 3]
    ys, xs = np.where(a > 20)
    cx = float(np.median(xs))
    feet_y = float(ys.max())
    char_h = float(ys.max() - ys.min() + 1)
    return cx, feet_y, char_h


def frame_to_cell(
    rgba: np.ndarray,
    cx: float,
    feet_y: float,
    scale: float,
    flip_x: bool = False,
    rotate_deg: float = 0.0,
    shift_x: int = 0,
    shift_y: int = 0,
    target_feet_y: int = 200,
) -> Image.Image:
    """Place a canonical-aligned 640x360 RGBA frame into a 192x208 cell without clipping."""
    img = Image.fromarray(rgba, mode="RGBA")
    if flip_x:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
        eff_cx = (SRC_W - 1) - cx
    else:
        eff_cx = cx

    if abs(rotate_deg) > 0.1:
        img = img.rotate(
            rotate_deg,
            resample=Image.BICUBIC,
            expand=False,
            center=(eff_cx, feet_y - 120.0),
        )

    nw = max(1, int(round(SRC_W * scale)))
    nh = max(1, int(round(SRC_H * scale)))
    resized = img.resize((nw, nh), Image.LANCZOS)

    paste_x = int(round(CELL_W / 2.0 - eff_cx * scale)) + shift_x
    paste_y = int(round(target_feet_y - feet_y * scale)) + shift_y

    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    cell.paste(resized, (paste_x, paste_y), resized)
    return cell


def ultra_calm_pingpong(frames: np.ndarray, count: int, center_frac: float, half_span_frames: int = 4) -> list[np.ndarray]:
    """Sample a tiny ~0.25s micro-span around center_frac with soft rest holds so ~1s Codex loops feel slow and serene."""
    n = len(frames)
    c = int(round(center_frac * (n - 1)))
    lo = max(0, c - half_span_frames)
    hi = min(n - 1, c + half_span_frames)
    # Cosine ease 0 -> 1 -> 0 so start & end dwell softly at rest (natural slow breathing, zero jerky turnaround)
    out = []
    for k in range(count):
        u = 0.5 * (1.0 - math.cos(2.0 * math.pi * k / float(count)))
        idx = int(round(lo + (hi - lo) * u))
        out.append(frames[max(0, min(n - 1, idx))])
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    clips = {}
    needed = [
        "idle", "glide", "catch", "hoard_gold", "overload_slump",
        "preen_wings", "work_busy", "work_review", "turn",
    ]
    for name in needed:
        clips[name] = decode_webm_rgba(name)
        print(f"Loaded {name}: {len(clips[name])} frames", flush=True)

    cx, feet_y, char_h = measure_canonical_box(clips["idle"])
    # Fit canonical character height (~266 px) nicely into ~174 px inside 192x208 cell
    # (leaves ~14 px top headroom for jumping/horns and ~10 px bottom margin, width ~152 px inside 192 px)
    target_char_h = 176.0
    scale = target_char_h / char_h
    print(f"Canonical: cx={cx:.1f}, feet_y={feet_y:.1f}, char_h={char_h:.1f}, scale={scale:.4f}", flush=True)

    sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (0, 0, 0, 0))

    def put_row(row_idx: int, cells: list[Image.Image]) -> None:
        for col_idx, cell in enumerate(cells):
            sheet.paste(cell, (col_idx * CELL_W, row_idx * CELL_H), cell)

    # Row 0: idle (6 frames, ~1.1s loop) - ultra-serene breathing hold around f0..f6 (0.25s span -> slow graceful breath!)
    r0_frames = ultra_calm_pingpong(clips["idle"], 6, center_frac=0.03, half_span_frames=3)
    put_row(0, [frame_to_cell(f, cx, feet_y, scale) for f in r0_frames])

    # Row 1: running-right (8 frames) - gentle ethereal hover-glide facing right (tiny 5-frame span, smooth +-1.5px float)
    r1_frames = ultra_calm_pingpong(clips["glide"], 8, center_frac=0.45, half_span_frames=4)
    put_row(1, [
        frame_to_cell(f, cx, feet_y, scale, flip_x=True, rotate_deg=-3.0, shift_y=-2 + int(round(1.5 * math.sin(2 * math.pi * k / 8))))
        for k, f in enumerate(r1_frames)
    ])

    # Row 2: running-left (8 frames) - gentle ethereal hover-glide facing left
    r2_frames = ultra_calm_pingpong(clips["glide"], 8, center_frac=0.45, half_span_frames=4)
    put_row(2, [
        frame_to_cell(f, cx, feet_y, scale, flip_x=False, rotate_deg=3.0, shift_y=-2 + int(round(1.5 * math.sin(2 * math.pi * k / 8))))
        for k, f in enumerate(r2_frames)
    ])

    # Row 3: waving / greeting (4 frames) - steady warm glow held at chest (no on/off strobe)
    r3_frames = ultra_calm_pingpong(clips["catch"], 4, center_frac=0.56, half_span_frames=3)
    put_row(3, [frame_to_cell(f, cx, feet_y, scale) for f in r3_frames])

    # Row 4: jumping / happy success (5 frames) - steady joyful treasure smile with gentle soft float
    r4_frames = ultra_calm_pingpong(clips["hoard_gold"], 5, center_frac=0.55, half_span_frames=3)
    hop_ys = [0, -2, -4, -2, 0]
    put_row(4, [frame_to_cell(f, cx, feet_y, scale, shift_y=hop_ys[k]) for k, f in enumerate(r4_frames)])

    # Row 5: failed / error (8 frames) - calm sustained slumped sigh (tiny 4-frame breath span)
    r5_frames = ultra_calm_pingpong(clips["overload_slump"], 8, center_frac=0.56, half_span_frames=4)
    put_row(5, [frame_to_cell(f, cx, feet_y, scale) for f in r5_frames])

    # Row 6: waiting / needs input (6 frames) - serene poised waiting stance (tiny 4-frame wing breath)
    r6_frames = ultra_calm_pingpong(clips["preen_wings"], 6, center_frac=0.46, half_span_frames=4)
    put_row(6, [frame_to_cell(f, cx, feet_y, scale) for f in r6_frames])

    # Row 7: running / active work (6 frames) - steady glowing cyan/purple compute aura (centered inside active glow, zero strobe!)
    r7_frames = ultra_calm_pingpong(clips["work_busy"], 6, center_frac=0.52, half_span_frames=4)
    put_row(7, [frame_to_cell(f, cx, feet_y, scale) for f in r7_frames])

    # Row 8: review / inspecting (6 frames) - calm focused scholarly review
    r8_frames = ultra_calm_pingpong(clips["work_review"], 6, center_frac=0.48, half_span_frames=4)
    put_row(8, [frame_to_cell(f, cx, feet_y, scale) for f in r8_frames])

    # Rows 9 & 10: 16 clockwise look-direction angles starting at 0 deg = Up, stepping 22.5 deg clockwise
    # 0=N, 1=NNE, 2=NE, 3=ENE, 4=E, 5=ESE, 6=SE, 7=SSE, 8=S, 9=SSW, 10=SW, 11=WSW, 12=W, 13=WNW, 14=NW, 15=NNW
    turn_f = clips["turn"]
    nt = len(turn_f)
    # In turn.webm: f0 is front; ~27% is open-eyed slight turn, ~38% is open-eyed 3/4 side-left
    f_front = clips["idle"][0]
    f_qleft = clips["glide"][int(round(0.45 * (len(clips["glide"]) - 1)))]
    f_sleft = turn_f[int(round(0.36 * (nt - 1)))]

    look_cells = []
    for k in range(16):
        ang_deg = k * 22.5
        rad = math.radians(ang_deg)
        dx = math.sin(rad)   # +1 = right (E), -1 = left (W)
        dy = -math.cos(rad)  # -1 = up (N), +1 = down (S)
        # Choose pose matching horizontal look magnitude
        if abs(dx) < 0.20:
            src = f_front
            flip = False
        elif abs(dx) < 0.72:
            src = f_qleft
            flip = dx > 0
        else:
            src = f_sleft
            flip = dx > 0
        tilt = -3.0 * dx
        sx = int(round(5 * dx))
        sy = int(round(4 * dy))
        look_cells.append(frame_to_cell(src, cx, feet_y, scale, flip_x=flip, rotate_deg=tilt, shift_x=sx, shift_y=sy))

    put_row(9, look_cells[:8])
    put_row(10, look_cells[8:])

    out_webp = OUT_DIR / "spritesheet_calm.webp"
    sheet.save(out_webp, "WEBP", lossless=True, quality=100, method=6)
    print(f"Saved {out_webp} ({out_webp.stat().st_size / 1e3:.1f} KB, {sheet.size})", flush=True)

    # Also save dark-checkerboard preview with grid lines for visual QA
    preview_w, preview_h = SHEET_W // 2, SHEET_H // 2
    pv_rgba = sheet.resize((preview_w, preview_h), Image.LANCZOS)
    yy, xx = np.mgrid[0:preview_h, 0:preview_w]
    chk = (((xx // 16) + (yy // 16)) % 2 == 0)
    bg = np.where(chk[..., None], np.array([42, 46, 56], np.uint8), np.array([30, 33, 41], np.uint8))
    arr_p = np.array(pv_rgba)
    a = arr_p[..., 3:4].astype(np.float32) / 255.0
    comp = (arr_p[..., :3].astype(np.float32) * a + bg.astype(np.float32) * (1.0 - a)).astype(np.uint8)
    # Faint cell grid lines
    cw2, ch2 = CELL_W // 2, CELL_H // 2
    for r in range(1, ROWS):
        comp[r * ch2, :, :] = [90, 95, 115]
    for c in range(1, COLS):
        comp[:, c * cw2, :] = [90, 95, 115]
    pv_path = OUT_DIR / "codex_sheet_preview.png"
    Image.fromarray(comp).save(pv_path, "PNG")
    print(f"Saved preview {pv_path}", flush=True)

    manifest = {
        "id": "gpt-dragon",
        "displayName": "GPT龙娘",
        "description": "清冷纯白远古白龙前辈桌宠（v3 精修人设版）",
        "spriteVersionNumber": 2,
        "spritesheetPath": "spritesheet_calm.webp",
    }
    (OUT_DIR / "pet.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("DONE!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

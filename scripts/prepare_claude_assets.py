"""Polish Claude-chan front keyframe (clean enclosed pure-white gaps) and scale-align sleeping keyframe."""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN\claude")
ASSETS = ROOT / "assets"


def extract_front_clean(ref_path: Path) -> Image.Image:
    im = Image.open(ref_path).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape

    non_white = (arr.min(axis=2) < 238) | (arr.max(axis=2) - arr.min(axis=2) > 15)
    col_any = non_white.any(axis=0)
    segs, in_seg, start = [], False, 0
    for x in range(w):
        if col_any[x] and not in_seg:
            in_seg, start = True, x
        elif not col_any[x] and in_seg:
            in_seg = False
            if x - start > 40:
                segs.append((start, x))
    if in_seg and w - start > 40:
        segs.append((start, w))

    x0, x1 = segs[0]
    cx0, cx1 = max(0, x0 - 12), min(w, x1 + 12)
    crop = arr[:, cx0:cx1, :]
    ch, cw, _ = crop.shape

    # Exterior flood-fill on near-white background
    is_bg_cand = (crop[:, :, 0] > 235) & (crop[:, :, 1] > 235) & (crop[:, :, 2] > 235) & (
        (crop.max(axis=2) - crop.min(axis=2)) < 16
    )
    bg = np.zeros((ch, cw), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(cw):
        for y in (0, ch - 1):
            if is_bg_cand[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    for y in range(ch):
        for x in (0, cw - 1):
            if is_bg_cand[y, x] and not bg[y, x]:
                bg[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < ch and 0 <= nx < cw and not bg[ny, nx] and is_bg_cand[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))

    # Clean tiny enclosed pure-white gaps (between boots at bottom & outer hair loops, never touching warm cream dress/face!)
    # Pure white paper background has R,G,B >= 245 and max-min <= 6; cream dress/skin has warmer tint (R-B >= 8 or B <= 242)
    pure_white = (~bg) & (crop[:, :, 0] >= 246) & (crop[:, :, 1] >= 246) & (crop[:, :, 2] >= 246) & (
        (crop.max(axis=2) - crop.min(axis=2)) <= 5
    )
    labeled, num = ndimage.label(pure_white)
    # Character bbox for spatial guard (protect inner face/collar/eyes region)
    fy, fx = np.where(~bg)
    top_y, bot_y = int(fy.min()), int(fy.max())
    left_x, right_x = int(fx.min()), int(fx.max())
    char_h = bot_y - top_y
    char_w = right_x - left_x
    mid_x = (left_x + right_x) / 2.0

    for cid in range(1, num + 1):
        comp = labeled == cid
        ys, xs = np.where(comp)
        area = len(xs)
        if area < 15 or area > 4000:
            continue
        cy_rel = (ys.mean() - top_y) / float(char_h)
        cx_dist = abs(xs.mean() - mid_x) / float(char_w)
        # Either between the boots (bottom 12%) OR outer hair loops (cx_dist > 0.25)
        if cy_rel > 0.88 or (cx_dist > 0.26 and cy_rel > 0.22):
            bg |= comp
            print(f"  Removed enclosed white gap: area={area}, cy_rel={cy_rel:.2f}, cx_dist={cx_dist:.2f}", flush=True)

    alpha = (~bg).astype(np.float32)
    border_fg = (~bg) & ndimage.binary_dilation(bg, iterations=1)
    lum = crop.mean(axis=2)
    sat = (crop.max(axis=2) - crop.min(axis=2)).astype(np.float32)
    fringe = border_fg & (lum > 200) & (sat < 22)
    alpha[fringe] = np.clip((242.0 - lum[fringe]) / 45.0, 0.0, 1.0)

    rgba = np.zeros((ch, cw, 4), dtype=np.uint8)
    rgba[..., :3] = crop
    rgba[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    ys, xs = np.where(rgba[..., 3] > 20)
    return Image.fromarray(rgba[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1], mode="RGBA")


def chroma_key_sleep_raw(sleep_jpg: Path) -> Image.Image:
    im = Image.open(sleep_jpg).convert("RGB")
    arr = np.array(im)
    r, g, b = arr[..., 0].astype(np.float32) / 255.0, arr[..., 1].astype(np.float32) / 255.0, arr[..., 2].astype(np.float32) / 255.0
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    delta = mx - mn
    nz = delta > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        sd = np.where(nz, delta, 1.0)
        hr = 60.0 * (((g - b) / sd) % 6.0)
        hg = 60.0 * (((b - r) / sd) + 2.0)
        hb = 60.0 * (((r - g) / sd) + 4.0)
    hue = np.where((mx == r) & nz, hr, np.where((mx == g) & nz, hg, np.where((mx == b) & nz, hb, 0.0)))
    sat = np.where(mx > 0, delta / np.maximum(mx, 1e-6), 0.0)

    in_hue = np.clip((hue - 64.0) / 8.0, 0.0, 1.0) * np.clip((173.0 - hue) / 8.0, 0.0, 1.0)
    sat_ramp = np.clip((sat - 0.14) / 0.12, 0.0, 1.0)
    val_ok = (mx >= 0.18).astype(np.float32)
    alpha_f = 1.0 - in_hue * sat_ramp * val_ok
    hard = ndimage.binary_opening(alpha_f > 0.5, iterations=1)
    alpha_f = np.where(hard | (alpha_f > 0.08), alpha_f, 0.0)

    # Despill green fringe
    out = arr.astype(np.float32).copy()
    ex_g = np.maximum(0.0, out[..., 1] - np.maximum(out[..., 0], out[..., 2]))
    edge = (alpha_f < 0.99) | (ex_g > 15.0)
    out[..., 1] = np.where(edge, out[..., 1] - ex_g * 0.92, out[..., 1])

    rgba = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha_f * 255.0, 0, 255).astype(np.uint8)

    ys, xs = np.where(rgba[..., 3] > 20)
    return Image.fromarray(rgba[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1], mode="RGBA")


def place_on_greenscreen(char: Image.Image, target_h: int, feet_y: int = 432) -> Image.Image:
    W, H = 832, 480
    scale = target_h / float(char.height)
    nw = max(1, int(round(char.width * scale)))
    nh = target_h
    resized = char.resize((nw, nh), Image.LANCZOS)
    arr = np.array(resized)
    bg = np.zeros((H, W, 3), dtype=np.uint8)
    bg[..., 1] = 255
    ox = (W - nw) // 2
    oy = feet_y - nh
    a = arr[..., 3:4].astype(np.float32) / 255.0
    comp = arr[..., :3].astype(np.float32) * a + bg[oy:oy + nh, ox:ox + nw].astype(np.float32) * (1.0 - a)
    bg[oy:oy + nh, ox:ox + nw] = np.clip(np.round(comp), 0, 255).astype(np.uint8)
    return Image.fromarray(bg, mode="RGB")


def main() -> int:
    front_char = extract_front_clean(ASSETS / "claude-ref-3view.jpg")
    front_char.save(ASSETS / "claude-front-transparent.png", "PNG")
    front_gs = place_on_greenscreen(front_char, target_h=344, feet_y=432)
    front_gs.save(ASSETS / "claude-front-832x480.png", "PNG")

    sleep_char = chroma_key_sleep_raw(ASSETS / "claude-sleep-raw.jpg")
    sleep_char.save(ASSETS / "claude-sleep-transparent.png", "PNG")
    # Match seated sleeping height (~78% of standing height = ~270px) so head size matches standing 1:1!
    sleep_gs = place_on_greenscreen(sleep_char, target_h=272, feet_y=432)
    sleep_gs.save(ASSETS / "claude-sleep-832x480.png", "PNG")

    # Side-by-side alignment verification image
    pair = Image.new("RGB", (832 * 2, 480))
    pair.paste(front_gs, (0, 0))
    pair.paste(sleep_gs, (832, 0))
    pair.save(ASSETS / "claude-front-sleep-pair.png", "PNG")
    print(f"Aligned front (344px) and sleep (272px) on feet_y=432!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

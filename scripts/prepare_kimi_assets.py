"""Prepare Kimi-chan (Moonshot / ZipZipPipe canon) aligned 832x480 keyframes & 512x512 avatar."""

from __future__ import annotations

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(r"D:\ElseProj\WAN\kimi")
ASSETS = ROOT / "assets"


def extract_front_clean(ref_path: Path) -> Image.Image:
    im = Image.open(ref_path).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape

    non_white = (arr.min(axis=2) < 238) | ((arr.max(axis=2) - arr.min(axis=2)) > 15)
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

    # Exterior flood-fill on pure/near-white background only
    is_bg_cand = (crop[:, :, 0] > 238) & (crop[:, :, 1] > 238) & (crop[:, :, 2] > 238) & (
        (crop.max(axis=2) - crop.min(axis=2)) < 12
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

    # Note: Kimi has luminous silver-white hair & crisp white attire with a fully closed dark-ink
    # silhouette; exterior flood-fill already extracts the background cleanly without punching
    # green holes into white hair highlights or lace.

    alpha = (~bg).astype(np.float32)
    border_fg = (~bg) & ndimage.binary_dilation(bg, iterations=1)
    lum = crop.mean(axis=2)
    sat = (crop.max(axis=2) - crop.min(axis=2)).astype(np.float32)
    fringe = border_fg & (lum > 210) & (sat < 16)
    alpha[fringe] = np.clip((246.0 - lum[fringe]) / 40.0, 0.0, 1.0)

    rgba = np.zeros((ch, cw, 4), dtype=np.uint8)
    rgba[..., :3] = crop
    rgba[..., 3] = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)

    ys, xs = np.where(rgba[..., 3] > 20)
    return Image.fromarray(rgba[int(ys.min()):int(ys.max()) + 1, int(xs.min()):int(xs.max()) + 1], mode="RGBA")


def chroma_key_green_raw(raw_jpg: Path) -> Image.Image:
    im = Image.open(raw_jpg).convert("RGB")
    arr = np.array(im)
    r = arr[..., 0].astype(np.float32) / 255.0
    g = arr[..., 1].astype(np.float32) / 255.0
    b = arr[..., 2].astype(np.float32) / 255.0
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
    if nw > 560:
        scale = 560.0 / float(char.width)
        nw = 560
        nh = max(1, int(round(char.height * scale)))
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


def make_avatar(front_rgba: Image.Image, out_path: Path) -> None:
    fw, fh = front_rgba.size
    crop_h = int(round(fh * 0.60))
    upper_alpha = np.array(front_rgba)[:crop_h, :, 3]
    _, uxs = np.where(upper_alpha > 20)
    x0 = max(0, int(uxs.min()) - 8) if len(uxs) else 0
    x1 = min(fw, int(uxs.max()) + 9) if len(uxs) else fw
    sub = front_rgba.crop((x0, 0, x1, crop_h))
    # Cool moonlit twilight backdrop for Kimi avatar
    canvas = Image.new("RGBA", (512, 512), (236, 240, 252, 255))
    pad = 16
    s = min((512 - 2 * pad) / sub.width, (512 - 2 * pad) / sub.height)
    nw, nh = int(round(sub.width * s)), int(round(sub.height * s))
    rs = sub.resize((nw, nh), Image.LANCZOS)
    canvas.alpha_composite(rs, ((512 - nw) // 2, 512 - nh - 8))
    canvas.save(out_path, "PNG")


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    front_char = extract_front_clean(ASSETS / "kimi-ref-3view.jpg")
    front_char.save(ASSETS / "kimi-front-transparent.png", "PNG")
    front_gs = place_on_greenscreen(front_char, target_h=344, feet_y=432)
    front_gs.save(ASSETS / "kimi-front-832x480.png", "PNG")
    make_avatar(front_char, ASSETS / "kimi-avatar.png")
    print(f"Front transparent: {front_char.size} -> saved kimi-front-832x480.png & kimi-avatar.png", flush=True)

    sleep_raw = ASSETS / "kimi-sleep-raw.jpg"
    if sleep_raw.exists():
        sleep_char = chroma_key_green_raw(sleep_raw)
        sleep_char.save(ASSETS / "kimi-sleep-transparent.png", "PNG")
        sleep_gs = place_on_greenscreen(sleep_char, target_h=312, feet_y=432)
        sleep_gs.save(ASSETS / "kimi-sleep-832x480.png", "PNG")
        pair = Image.new("RGB", (832 * 2, 480))
        pair.paste(front_gs, (0, 0))
        pair.paste(sleep_gs, (832, 0))
        pair.save(ASSETS / "kimi-front-sleep-pair.png", "PNG")
        print(f"Sleep transparent: {sleep_char.size} -> saved kimi-sleep-832x480.png", flush=True)

    flute_raw = ASSETS / "kimi-flute-raw.jpg"
    if flute_raw.exists():
        flute_char = chroma_key_green_raw(flute_raw)
        flute_char.save(ASSETS / "kimi-flute-transparent.png", "PNG")
        flute_gs = place_on_greenscreen(flute_char, target_h=344, feet_y=432)
        flute_gs.save(ASSETS / "kimi-flute-832x480.png", "PNG")
        pair = Image.new("RGB", (832 * 2, 480))
        pair.paste(front_gs, (0, 0))
        pair.paste(flute_gs, (832, 0))
        pair.save(ASSETS / "kimi-front-flute-pair.png", "PNG")
        print(f"Flute transparent: {flute_char.size} -> saved kimi-flute-832x480.png", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

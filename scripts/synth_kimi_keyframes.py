"""Synthesize clean aligned Kimi sleep & flute keyframes via local Wan 2.2 I2V from kimi-front-832x480.png.

Used when external image-generation APIs experience transient capacity outages (HTTP 503):
starts pixel-for-pixel from the approved front keyframe so character design, 2.05-head proportion,
lineart weight, and palette remain 100% locked!
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, r"D:\ElseProj\WAN\scripts")
import batch_generate_kimi as bg  # noqa: E402
import prepare_kimi_assets as pka  # noqa: E402

ASSETS = bg.KIMI_DIR / "assets"
SYNTH_DIR = bg.KIMI_DIR / "synth_kf"


def extract_frame_rgb(mp4: Path, frame_idx: int) -> Image.Image:
    w, h, _ = bg.probe_video(mp4)
    raw = subprocess.check_output([
        bg.FFMPEG, "-loglevel", "error", "-i", str(mp4),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    n = len(raw) // (w * h * 3)
    idx = max(0, min(n - 1, frame_idx))
    arr = np.frombuffer(raw, np.uint8).reshape(n, h, w, 3)
    return Image.fromarray(arr[idx], mode="RGB")


def save_mp4_sheet(mp4: Path, out_png: Path, indices: list[int]) -> None:
    w, h, _ = bg.probe_video(mp4)
    raw = subprocess.check_output([
        bg.FFMPEG, "-loglevel", "error", "-i", str(mp4),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    n = len(raw) // (w * h * 3)
    arr = np.frombuffer(raw, np.uint8).reshape(n, h, w, 3)
    cols = 4
    rows = (len(indices) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), (0, 255, 0))
    for i, idx in enumerate(indices):
        k = max(0, min(n - 1, idx))
        r, c = divmod(i, cols)
        sheet.paste(Image.fromarray(arr[k], mode="RGB"), (c * w, r * h))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, "PNG")


def clean_and_place(raw_rgb: Image.Image, target_h: int, out_trans: Path, out_gs: Path, out_pair: Path) -> None:
    tmp_jpg = out_trans.with_suffix(".tmp.png")
    raw_rgb.save(tmp_jpg, "PNG")
    char = pka.chroma_key_green_raw(tmp_jpg)
    tmp_jpg.unlink(missing_ok=True)
    char.save(out_trans, "PNG")
    gs = pka.place_on_greenscreen(char, target_h=target_h, feet_y=432)
    gs.save(out_gs, "PNG")
    front_gs = Image.open(ASSETS / bg.FRONT_IMG).convert("RGB")
    pair = Image.new("RGB", (832 * 2, 480))
    pair.paste(front_gs, (0, 0))
    pair.paste(gs, (832, 0))
    pair.save(out_pair, "PNG")
    print(f"Saved {out_gs.name} (char={char.size}, target_h={target_h}) & {out_pair.name}", flush=True)


def main() -> int:
    SYNTH_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ASSETS / bg.FRONT_IMG, bg.COMFY_IN / bg.FRONT_IMG)

    sleep_prompt = (
        bg.PREFIX
        + "清冷月光Kimi娘夜意渐浓，缓缓阖上沉静的月光银紫蓝眼眸，双腿并拢轻盈优雅地屈膝缓缓坐到地面上蜷坐成安详的睡姿，"
        + "纤细双手温柔地轻抱住银色长笛贴在胸前与膝上，超长银白冰蓝波浪长发、深藏青星空披肩与非对称星纱琴键裙摆在身侧柔顺铺展，"
        + "小脑袋向肩侧轻轻微歪陷入宁静空灵的月夜熟睡中，画面无任何文字无Zzz无光效，最后保持静止熟睡坐姿直到结束。"
    )
    flute_prompt = (
        bg.PREFIX
        + "清冷空灵的月光Kimi娘原地保持优雅微错步正面站立（双脚不动，不坐下），"
        + "她纤细优雅的双手流畅地从左侧腰间取下银色长笛，将修长精致的银色长笛举起横向贴在唇边并伸向画面右侧，"
        + "双手指尖轻盈优雅地按在银色长笛笛孔上，微微侧首、缓缓轻阖起沉静的月光银紫蓝眼眸沉浸于吹奏《无声月面》，"
        + "画面干净清晰、无多余光效无音符文字遮挡，最后稳定保持优雅闭目横吹银色长笛的唯美定格姿势直到结束。"
    )
    neg = bg.DEFAULT_NEG + "，枕头，床，沙发，垫子，漂浮文字，Zzz，气泡，音符遮脸，多余的乐器，小提琴"

    proc = bg.ensure_comfy_running()
    try:
        sleep_mp4 = SYNTH_DIR / "synth_sleep.mp4"
        if not sleep_mp4.exists():
            wf = bg.build_workflow(
                name="synth_sleep",
                prompt_text=sleep_prompt,
                start_image=bg.FRONT_IMG,
                end_image=None,
                negative_text=neg,
                length=65,
                seed=8391,
            )
            bg.run_comfy_job(wf, sleep_mp4, "synth_sleep")
        save_mp4_sheet(sleep_mp4, SYNTH_DIR / "synth_sleep_sheet.png", [0, 12, 24, 36, 44, 52, 58, 64])
        clean_and_place(
            extract_frame_rgb(sleep_mp4, 62),
            target_h=308,
            out_trans=ASSETS / "kimi-sleep-transparent.png",
            out_gs=ASSETS / bg.SLEEP_IMG,
            out_pair=ASSETS / "kimi-front-sleep-pair.png",
        )

        flute_mp4 = SYNTH_DIR / "synth_flute.mp4"
        if not flute_mp4.exists():
            wf = bg.build_workflow(
                name="synth_flute",
                prompt_text=flute_prompt,
                start_image=bg.FRONT_IMG,
                end_image=None,
                negative_text=neg,
                length=65,
                seed=8392,
            )
            bg.run_comfy_job(wf, flute_mp4, "synth_flute")
        save_mp4_sheet(flute_mp4, SYNTH_DIR / "synth_flute_sheet.png", [0, 12, 24, 36, 44, 52, 58, 64])
        clean_and_place(
            extract_frame_rgb(flute_mp4, 62),
            target_h=344,
            out_trans=ASSETS / "kimi-flute-transparent.png",
            out_gs=ASSETS / bg.FLUTE_IMG,
            out_pair=ASSETS / "kimi-front-flute-pair.png",
        )
        print("ALL SYNTH KEYFRAMES READY!", flush=True)
        return 0
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())

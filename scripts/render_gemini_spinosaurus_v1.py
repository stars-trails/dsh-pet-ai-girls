"""Prepare & render seamless 2-part Version 1 (human arched-back crab-cat) spinosaurus.webm on HP Workstation."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, r"D:\ElseProj\WAN\scripts")
import batch_generate_gemini as bg  # noqa: E402
import prepare_gemini_assets as pga  # noqa: E402

ASSETS = bg.GEM_DIR / "assets"
SPINO_RAW = ASSETS / "gemini-spino-v1-raw.jpg"
SPINO_IMG = "gemini-spino-v1-832x480.png"


def prepare_spino_keyframe(target_h: int = 342, feet_y: int = 432) -> None:
    char = pga.chroma_key_sleep_raw(SPINO_RAW)
    char.save(ASSETS / "gemini-spino-v1-transparent.png", "PNG")
    spino_gs = pga.place_on_greenscreen(char, target_h=target_h, feet_y=feet_y)
    spino_gs.save(ASSETS / SPINO_IMG, "PNG")

    front_gs = Image.open(ASSETS / bg.FRONT_IMG).convert("RGB")
    pair = Image.new("RGB", (832 * 2, 480))
    pair.paste(front_gs, (0, 0))
    pair.paste(spino_gs, (832, 0))
    pair.save(ASSETS / "gemini-front-spino-pair.png", "PNG")
    print(f"Spino transparent: {char.size} -> saved {SPINO_IMG} & gemini-front-spino-pair.png", flush=True)


def stitch_step03_pair(s3_in: Path, s3_out: Path, s3_combined: Path) -> None:
    """Concatenate spinosaurus_in + spinosaurus_out (dropping 1 duplicate middle frame) into one seamless step03 VP9-Alpha."""
    w, h = bg.CANVAS_W, bg.CANVAS_H
    fsize = w * h * 4

    def decode_rgba(path: Path) -> list[bytes]:
        raw = subprocess.check_output([
            bg.FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(path),
            "-f", "rawvideo", "-pix_fmt", "rgba", "-",
        ])
        n = len(raw) // fsize
        return [raw[i * fsize:(i + 1) * fsize] for i in range(n)]

    f_in = decode_rgba(s3_in)
    f_out = decode_rgba(s3_out)
    # Drop first frame of f_out so the peak keyframe isn't duplicated
    frames = f_in + f_out[1:]
    print(f"  Stitching spinosaurus: {len(f_in)} + {len(f_out) - 1} = {len(frames)} frames ({len(frames)/bg.THUMB_FPS:.2f}s)", flush=True)

    p = subprocess.Popen(
        [bg.FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(bg.THUMB_FPS), "-i", "-",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "24", "-b:v", "0",
         "-auto-alt-ref", "0", "-deadline", "good", "-cpu-used", "4", "-an", str(s3_combined)],
        stdin=subprocess.PIPE,
    )
    for fr in frames:
        p.stdin.write(fr)
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("Failed to stitch spinosaurus step03")


def render_spinosaurus() -> None:
    shutil.copy2(ASSETS / bg.FRONT_IMG, bg.COMFY_IN / bg.FRONT_IMG)
    shutil.copy2(ASSETS / SPINO_IMG, bg.COMFY_IN / SPINO_IMG)

    tx_path = bg.GEM_DIR / "step03" / "canonical_transform.json"
    tx = json.loads(tx_path.read_text(encoding="utf-8"))

    spino_neg = (
        bg.DEFAULT_NEG + "，恐龙背帆，恐龙背鳍，魔法翅膀，多余的光效圆环，光柱，长出怪物背刺，变身成动物"
    )
    prompt_in = (
        bg.PREFIX
        + "星辰猫娘突然像受惊应激的小猫一样瞬间进入爆笑可爱的「弓腰炸毛棘背龙形态」！她猛地一惊，"
        + "侧过半个身子僵直踮起脚尖向旁小跳半步，腰背高高弓起缩肩戒备，双手猛地蜷成防御小猫爪护在胸前；"
        + "同时毛绒猫耳刷地压平变成威风又滑稽的飞机耳，头顶呆毛炸成锯齿闪电状、满头蓝紫粉卷发与身后大猫尾全部静电般疯狂炸毛蓬起变成超大鸡毛掸子，"
        + "左粉右金异色瞳圆瞪带着羞恼薄红、张开小嘴露出两颗雪白小虎牙霸气地「哈——」了一声示威（纯正猫猫应激弓背炸毛，无任何恐龙背帆或光效），"
        + "最终定格在张牙舞爪的弓腰炸毛哈气姿势。"
    )
    prompt_out = (
        bg.PREFIX
        + "正处于侧身踮脚弓腰炸毛、锯齿呆毛、飞机耳与鸡毛掸子巨尾状态并张口露小虎牙哈气的星辰猫娘，"
        + "先维持着弓背炸毛姿势气鼓鼓地微微晃了晃小猫爪哈完最后一口气，随即察觉没事似的微微一愣、眼神一松泄了气；"
        + "她略带不好意思地放下小猫爪、脚跟稳稳落回地面站直舒展腰背，压平的飞机耳啪地竖回乖巧猫耳，锯齿呆毛弹回柔和弧线，"
        + "炸成鸡毛掸子的蓬松蓝紫大猫尾与头发柔顺服帖地垂落回原状，无缝恢复端庄俏皮的标准正面站立。"
    )

    jobs = [
        {"name": "spinosaurus_in", "start": bg.FRONT_IMG, "end": SPINO_IMG, "seed": 7231, "length": 65, "prompt": prompt_in},
        {"name": "spinosaurus_out", "start": SPINO_IMG, "end": bg.FRONT_IMG, "seed": 7232, "length": 65, "prompt": prompt_out},
    ]

    proc = bg.ensure_comfy_running()
    try:
        s3_parts = []
        for j in jobs:
            name = j["name"]
            mp4 = bg.GEM_DIR / "video" / f"{name}.mp4"
            s2 = bg.GEM_DIR / "step02" / f"{name}.webm"
            s3 = bg.GEM_DIR / "step03" / f"{name}.webm"
            print(f"\n=== gemini/{name} (length={j['length']}) ===", flush=True)
            wf = bg.build_workflow(
                name=name,
                prompt_text=j["prompt"],
                start_image=j["start"],
                end_image=j["end"],
                negative_text=spino_neg,
                length=j["length"],
                seed=j["seed"],
            )
            bg.run_comfy_job(wf, mp4, name)
            bg.chroma_key_mp4(mp4, s2)
            bg.normalize_step03(s2, s3, tx, is_drag_pendulum=False)
            s3_parts.append(s3)

        s3_comb = bg.GEM_DIR / "step03" / "spinosaurus.webm"
        s4_final = bg.GEM_DIR / "step04" / "spinosaurus.webm"
        pv_final = bg.GEM_DIR / "previews" / "spinosaurus_preview.png"
        stitch_step03_pair(s3_parts[0], s3_parts[1], s3_comb)
        bg.tone_locked_step04(s3_comb, s4_final, "spinosaurus")
        bg.make_preview_sheet(s4_final, pv_final, num_frames=12)
        print(f"\nDONE! Saved {s4_final} ({s4_final.stat().st_size / 1e3:.1f} KB) & {pv_final}", flush=True)
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prep-only", action="store_true")
    parser.add_argument("--target-h", type=int, default=342)
    args = parser.parse_args()

    if args.prep_only:
        prepare_spino_keyframe(target_h=args.target_h)
        return 0
    if not (ASSETS / SPINO_IMG).exists():
        prepare_spino_keyframe(target_h=args.target_h)
    render_spinosaurus()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Regenerate v3 drag animation: Cool ethereal white-dragon fairy (清冷仙子) playfully picked up."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import requests

ROOT = Path(r"D:\ElseProj\WAN")
V3_DIR = ROOT / "v3"
COMFY_DIR = ROOT / "ComfyUI_windows_portable"
COMFY_PY = COMFY_DIR / "python_embeded" / "python.exe"
COMFY_MAIN = COMFY_DIR / "ComfyUI" / "main.py"
COMFY_OUT = COMFY_DIR / "ComfyUI" / "output"
COMFY_URL = "http://127.0.0.1:8188"

NEG_PROMPT = (
    "大睁圆眼，呆萌睁大眼睛，惊慌张大嘴，张嘴大叫，O型嘴，夸张表情，颜艺，满脸通红，害羞大哭，"
    "乱踢乱蹬，手舞足蹈，T字形张开双臂，站立不动，落回地面站直，"
    "色调艳丽，过曝，静态，细节模糊不清，字幕，水印，文字，风格变化，画质差，低质量，"
    "残缺，多余的手指，畸形的手，畸形的脸，多余的翅膀，多余的尾巴，"
    "背景变色，背景出现杂物或阴影，出现人手，出现鼠标光标，出现绳子，切边"
)

DRAG_PROMPT = (
    "纯正#00FF00绿幕背景，精致二次元日系Q版仙气动画。"
    "画面中央的白龙娘清冷仙子（银白长卷发、白紫双龙角、白色盘扣发饰、清冷半垂的紫水晶眼眸、白紫薄龙翼、白紫鳞片长尾、白色高领广袖开叉仙裙）"
    "被无形力量轻轻拎住后领口悬空提离地面，面对捉弄依然保持着清冷仙子的端庄、从容与极度克制的无奈："
    "她的眼型全程保持原画中清冷高雅的半垂眼睑（绝对不要睁大圆眼，不要呆萌惊慌），"
    "刚悬空时仅长睫轻颤、轻轻闭眼再缓缓睁开，紫水晶眼眸半眯着向斜上方淡淡瞥来一眼，流露出「又在胡闹，真拿你没办法」的清冷无奈与一丝克制微嗔；"
    "樱唇始终优雅轻抿（绝不张大嘴），脸颊仅泛起极淡极克制的一抹薄红。"
    "仪态从容端庄：她不挣扎、不乱踢腿，只把两只纤细小手优雅轻拢在胸前广袖中护住衣襟，双腿自然优雅地并拢、脚尖向下轻垂悬空；"
    "银白长卷发与白紫轻纱裙摆、广袖在空中随微风与轻柔晃动缓缓飘逸，仙气十足。"
    "只有背后的白紫薄翼轻轻向内收拢、翼尖极轻颤动了一下，白紫鳞尾悄悄卷贴裙侧、尾尖带着一丝别扭轻轻摆动两下，悄悄泄露清冷仙子被捉弄后的小情绪。"
    "全程优雅悬空轻晃直到结束，绝对不要落回地面站直。纯绿背景干净无阴影无手部无道具，人物完整留在绿幕内不切边。"
)


def ensure_comfy_running() -> subprocess.Popen | None:
    try:
        r = requests.get(f"{COMFY_URL}/system_stats", timeout=2)
        if r.status_code == 200:
            print("ComfyUI already running.", flush=True)
            return None
    except Exception:
        pass
    print("Launching ComfyUI server...", flush=True)
    log_out = open(ROOT / "comfy_run_stdout.log", "w", encoding="utf-8")
    log_err = open(ROOT / "comfy_run_stderr.log", "w", encoding="utf-8")
    proc = subprocess.Popen(
        [str(COMFY_PY), "-s", str(COMFY_MAIN), "--listen", "127.0.0.1", "--port", "8188", "--windows-standalone-build"],
        cwd=str(COMFY_DIR),
        stdout=log_out,
        stderr=log_err,
    )
    for i in range(60):
        time.sleep(2)
        if proc.poll() is not None:
            raise RuntimeError(f"ComfyUI exited early with code {proc.returncode}")
        try:
            r = requests.get(f"{COMFY_URL}/system_stats", timeout=2)
            if r.status_code == 200:
                print(f"ComfyUI ready in {(i + 1) * 2}s.", flush=True)
                return proc
        except Exception:
            pass
    raise RuntimeError("Timed out waiting for ComfyUI to start.")


def build_i2v_workflow(
    name: str,
    prompt_text: str,
    start_image: str,
    length: int = 97,
    seed: int = 8462,
    width: int = 832,
    height: int = 480,
    fps: int = 16,
    steps: int = 4,
    split_step: int = 2,
    shift: float = 5.0,
) -> dict:
    return {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"}},
        "2": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"}},
        "3": {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "model": ["1", 0],
                "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
                "strength_model": 1.0,
            },
        },
        "4": {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {
                "model": ["2", 0],
                "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
                "strength_model": 1.0,
            },
        },
        "5": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["3", 0], "shift": shift}},
        "6": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["4", 0], "shift": shift}},
        "7": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"},
        },
        "8": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt_text, "clip": ["7", 0]}},
        "10": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG_PROMPT, "clip": ["7", 0]}},
        "11": {"class_type": "LoadImage", "inputs": {"image": start_image}},
        "13": {
            "class_type": "WanImageToVideo",
            "inputs": {
                "positive": ["9", 0],
                "negative": ["10", 0],
                "vae": ["8", 0],
                "width": width,
                "height": height,
                "length": length,
                "batch_size": 1,
                "start_image": ["11", 0],
            },
        },
        "14": {
            "class_type": "KSamplerAdvanced",
            "inputs": {
                "model": ["5", 0],
                "add_noise": "enable",
                "noise_seed": seed,
                "steps": steps,
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "positive": ["13", 0],
                "negative": ["13", 1],
                "latent_image": ["13", 2],
                "start_at_step": 0,
                "end_at_step": split_step,
                "return_with_leftover_noise": "enable",
            },
        },
        "15": {
            "class_type": "KSamplerAdvanced",
            "inputs": {
                "model": ["6", 0],
                "add_noise": "disable",
                "noise_seed": seed,
                "steps": steps,
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "positive": ["13", 0],
                "negative": ["13", 1],
                "latent_image": ["14", 0],
                "start_at_step": split_step,
                "end_at_step": steps,
                "return_with_leftover_noise": "disable",
            },
        },
        "16": {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["8", 0]}},
        "17": {"class_type": "CreateVideo", "inputs": {"images": ["16", 0], "fps": fps}},
        "18": {
            "class_type": "SaveVideo",
            "inputs": {"video": ["17", 0], "filename_prefix": f"wan_pet/{name}", "format": "mp4", "codec": "auto"},
        },
    }


def run_job(workflow: dict, out_mp4: Path, tag: str) -> Path:
    wf_path = V3_DIR / "workflows" / f"{tag}_api.json"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")

    r = requests.post(f"{COMFY_URL}/prompt", json={"prompt": workflow}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rejected prompt ({r.status_code}): {r.text}")
    prompt_id = r.json()["prompt_id"]
    print(f"Queued {tag} (prompt_id={prompt_id})...", flush=True)

    t0 = time.time()
    while True:
        time.sleep(3)
        h = requests.get(f"{COMFY_URL}/history/{prompt_id}", timeout=15).json()
        if prompt_id in h:
            entry = h[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI execution error: {json.dumps(status, ensure_ascii=False)}")
            outputs = entry.get("outputs", {})
            video_file = None
            for node_out in outputs.values():
                for key in ("images", "videos", "gifs"):
                    for item in node_out.get(key, []):
                        fn = item.get("filename", "")
                        sub = item.get("subfolder", "")
                        if fn.endswith((".mp4", ".webm", ".mkv")):
                            video_file = COMFY_OUT / sub / fn
                            break
            if not video_file or not video_file.exists():
                cands = sorted((COMFY_OUT / "wan_pet").glob(f"{tag}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
                if cands:
                    video_file = cands[0]
            if not video_file or not video_file.exists():
                raise RuntimeError(f"Output video not found. outputs={outputs}")
            out_mp4.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video_file, out_mp4)
            print(f"Generated {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB) in {time.time() - t0:.1f}s", flush=True)
            return out_mp4
        elapsed = time.time() - t0
        if int(elapsed) % 30 < 3:
            print(f"  still running {tag} ({elapsed:.0f}s)...", flush=True)


def main() -> int:
    start_img_name = "gpt-dragon-v3-front-832x480.png"
    proc = ensure_comfy_running()
    try:
        wf = build_i2v_workflow(
            name="v3_drag_fairy",
            prompt_text=DRAG_PROMPT,
            start_image=start_img_name,
            length=97,
            seed=8462,
        )
        out_mp4 = V3_DIR / "video" / "drag.mp4"
        run_job(wf, out_mp4, "v3_drag_fairy")
        print("SUCCESS fairy drag (97 frames = 6.06s)!", flush=True)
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

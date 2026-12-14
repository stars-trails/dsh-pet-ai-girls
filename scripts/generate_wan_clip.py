"""Generate a GPT Dragon Girl green-screen animation clip via local ComfyUI Wan2.2 FLF2V + LightX2V 4-step."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

ROOT = Path(r"D:\ElseProj\WAN")
COMFY_DIR = ROOT / "ComfyUI_windows_portable"
COMFY_PY = COMFY_DIR / "python_embeded" / "python.exe"
COMFY_MAIN = COMFY_DIR / "ComfyUI" / "main.py"
COMFY_OUT = COMFY_DIR / "ComfyUI" / "output"
COMFY_URL = "http://127.0.0.1:8188"

DEFAULT_NEG = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，水印，文字，风格变化，画质差，低质量，"
    "JPEG压缩残留，残缺，多余的手指，畸形的手，畸形的脸，毁容，多余的翅膀，多余的尾巴，"
    "背景变色，背景出现杂物或阴影，人物漂移出画幅，人物放大缩小，镜头推拉晃动，切边"
)


def build_flf2v_workflow(
    name: str,
    prompt_text: str,
    start_image: str = "gpt-dragon-front-832x480.png",
    end_image: str = "gpt-dragon-front-832x480.png",
    negative_text: str = DEFAULT_NEG,
    width: int = 832,
    height: int = 480,
    length: int = 81,
    fps: int = 16,
    seed: int = 4201,
    steps: int = 4,
    split_step: int = 2,
    shift: float = 5.0,
    cfg: float = 1.0,
) -> dict:
    return {
        "1": {
            "class_type": "UnetLoaderGGUF",
            "inputs": {"unet_name": "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"},
        },
        "2": {
            "class_type": "UnetLoaderGGUF",
            "inputs": {"unet_name": "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"},
        },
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
        "5": {
            "class_type": "ModelSamplingSD3",
            "inputs": {"model": ["3", 0], "shift": shift},
        },
        "6": {
            "class_type": "ModelSamplingSD3",
            "inputs": {"model": ["4", 0], "shift": shift},
        },
        "7": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                "type": "wan",
                "device": "default",
            },
        },
        "8": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "wan_2.1_vae.safetensors"},
        },
        "9": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt_text, "clip": ["7", 0]},
        },
        "10": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative_text, "clip": ["7", 0]},
        },
        "11": {
            "class_type": "LoadImage",
            "inputs": {"image": start_image},
        },
        "12": {
            "class_type": "LoadImage",
            "inputs": {"image": end_image},
        },
        "13": {
            "class_type": "WanFirstLastFrameToVideo",
            "inputs": {
                "positive": ["9", 0],
                "negative": ["10", 0],
                "vae": ["8", 0],
                "width": width,
                "height": height,
                "length": length,
                "batch_size": 1,
                "start_image": ["11", 0],
                "end_image": ["12", 0],
            },
        },
        "14": {
            "class_type": "KSamplerAdvanced",
            "inputs": {
                "model": ["5", 0],
                "add_noise": "enable",
                "noise_seed": seed,
                "steps": steps,
                "cfg": cfg,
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
                "cfg": cfg,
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
        "16": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["15", 0], "vae": ["8", 0]},
        },
        "17": {
            "class_type": "CreateVideo",
            "inputs": {"images": ["16", 0], "fps": fps},
        },
        "18": {
            "class_type": "SaveVideo",
            "inputs": {
                "video": ["17", 0],
                "filename_prefix": f"wan_pet/{name}",
                "format": "mp4",
                "codec": "auto",
            },
        },
    }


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


def run_job(workflow: dict, name: str) -> Path:
    wf_path = ROOT / "workflows" / f"{name}_api.json"
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")

    r = requests.post(f"{COMFY_URL}/prompt", json={"prompt": workflow}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"ComfyUI rejected prompt ({r.status_code}): {r.text}")
    prompt_id = r.json()["prompt_id"]
    print(f"Queued {name} (prompt_id={prompt_id})...", flush=True)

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
                # Fallback: newest file in output/wan_pet
                candidates = sorted((COMFY_OUT / "wan_pet").glob(f"{name}*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
                if candidates:
                    video_file = candidates[0]
            if not video_file or not video_file.exists():
                raise RuntimeError(f"Completed but output video not found. outputs={outputs}")
            dst = ROOT / "video" / f"{name}.mp4"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(video_file, dst)
            print(f"Generated {dst} ({dst.stat().st_size / 1e6:.2f} MB) in {time.time() - t0:.1f}s", flush=True)
            return dst
        elapsed = time.time() - t0
        if int(elapsed) % 30 < 3:
            print(f"  still running {name} ({elapsed:.0f}s)...", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--start-image", default="gpt-dragon-front-832x480.png")
    parser.add_argument("--end-image", default="gpt-dragon-front-832x480.png")
    parser.add_argument("--width", type=int, default=832)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--length", type=int, default=81)
    parser.add_argument("--fps", type=int, default=16)
    parser.add_argument("--seed", type=int, default=4201)
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument("--split-step", type=int, default=2)
    parser.add_argument("--shift", type=float, default=5.0)
    parser.add_argument("--skip-post", action="store_true")
    args = parser.parse_args()

    proc = ensure_comfy_running()
    try:
        wf = build_flf2v_workflow(
            name=args.name,
            prompt_text=args.prompt,
            start_image=args.start_image,
            end_image=args.end_image,
            width=args.width,
            height=args.height,
            length=args.length,
            fps=args.fps,
            seed=args.seed,
            steps=args.steps,
            split_step=args.split_step,
            shift=args.shift,
        )
        mp4 = run_job(wf, args.name)
        if not args.skip_post:
            subprocess.run(
                [str(COMFY_PY), str(ROOT / "scripts" / "process_greenscreen.py"), str(mp4)],
                check=True,
            )
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

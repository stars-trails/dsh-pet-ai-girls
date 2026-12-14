"""Resilient multi-connection HTTP Range downloader for Wan2.2 models (proxy + hf-mirror fallback)."""

from __future__ import annotations

import json
import os
import socket
import struct
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

socket.setdefaulttimeout(45)

ROOT = Path(r"D:\ElseProj\WAN\models")
PROXIES = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
CHUNK_SIZE = 16 * 1024 * 1024  # 16 MB per Range chunk
WORKERS = 4

FILES = [
    (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan_2.1_vae.safetensors",
        ROOT / "vae" / "wan_2.1_vae.safetensors",
        250_000_000,
    ),
    (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        ROOT / "loras" / "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
        1_200_000_000,
    ),
    (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        ROOT / "loras" / "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
        1_200_000_000,
    ),
    (
        "Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        ROOT / "text_encoders" / "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        6_500_000_000,
    ),
    (
        "QuantStack/Wan2.2-I2V-A14B-GGUF/resolve/main/HighNoise/Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf",
        ROOT / "unet" / "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf",
        9_500_000_000,
    ),
    (
        "QuantStack/Wan2.2-I2V-A14B-GGUF/resolve/main/LowNoise/Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf",
        ROOT / "unet" / "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf",
        9_500_000_000,
    ),
]


def verify_header(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            if path.suffix == ".gguf":
                return f.read(4) == b"GGUF"
            if path.suffix == ".safetensors":
                hdr_len = struct.unpack("<Q", f.read(8))[0]
                if hdr_len == 0 or hdr_len > 50_000_000:
                    return False
                hdr = json.loads(f.read(hdr_len).decode("utf-8"))
                return isinstance(hdr, dict) and len(hdr) > 0
    except Exception:
        return False
    return True


def pick_endpoint(rel_path: str) -> tuple[str, dict | None, str, int]:
    """Try huggingface via proxy first, fall back to hf-mirror direct."""
    candidates = [
        (f"https://huggingface.co/{rel_path}", PROXIES, "hf-proxy"),
        (f"https://hf-mirror.com/{rel_path}", None, "hf-mirror-direct"),
    ]
    last_err = None
    for round_i in range(3):
        for url, prox, label in candidates:
            try:
                r = requests.get(
                    url,
                    headers={"Range": "bytes=0-0"},
                    allow_redirects=True,
                    proxies=prox,
                    timeout=(15, 25),
                    stream=True,
                )
                r.raise_for_status()
                cr = r.headers.get("Content-Range", "")
                size = int(cr.split("/")[-1]) if "/" in cr else int(r.headers.get("Content-Length", "0"))
                final_url = r.url
                r.close()
                if size > 0:
                    print(f"Selected endpoint [{label}] size={size/1e6:.1f} MB", flush=True)
                    return url, prox, final_url, size
            except Exception as e:
                print(f"  endpoint [{label}] failed: {e}", flush=True)
                last_err = e
        time.sleep(3)
    raise RuntimeError(f"All endpoints failed: {last_err}")


def download_file(rel_path: str, dst: Path, min_bytes: int) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size >= min_bytes and verify_header(dst):
        print(f"SKIP {dst.name} ({dst.stat().st_size/1e6:.1f} MB verified)", flush=True)
        return

    base_url, prox, final_url, total_size = pick_endpoint(rel_path)

    tmp = dst.with_suffix(dst.suffix + ".part")
    state_file = dst.with_suffix(dst.suffix + ".done.json")
    num_chunks = (total_size + CHUNK_SIZE - 1) // CHUNK_SIZE

    done_chunks: set[int] = set()
    if tmp.exists() and tmp.stat().st_size == total_size and state_file.exists():
        try:
            saved = json.loads(state_file.read_text(encoding="utf-8"))
            if saved.get("total_size") == total_size and saved.get("chunk_size") == CHUNK_SIZE:
                done_chunks = set(saved.get("done", []))
        except Exception:
            done_chunks = set()
    else:
        with open(tmp, "wb") as f:
            f.truncate(total_size)

    pending = [i for i in range(num_chunks) if i not in done_chunks]
    print(f"START {dst.name}: {total_size/1e6:.1f} MB ({len(pending)}/{num_chunks} chunks left, {WORKERS} threads)", flush=True)

    lock = threading.Lock()
    session_bytes = 0
    t0 = time.time()
    last_log = [t0]

    def fetch_chunk(idx: int) -> int:
        start = idx * CHUNK_SIZE
        end = min(start + CHUNK_SIZE - 1, total_size - 1)
        expected = end - start + 1
        for attempt in range(1, 20):
            # Alternate between selected endpoint and hf-mirror direct on repeated failures
            if attempt <= 3:
                req_url, req_prox = (final_url if attempt == 1 else base_url), prox
            elif attempt % 2 == 0:
                req_url, req_prox = f"https://hf-mirror.com/{rel_path}", None
            else:
                req_url, req_prox = f"https://huggingface.co/{rel_path}", PROXIES
            try:
                with requests.get(
                    req_url,
                    headers={"Range": f"bytes={start}-{end}"},
                    allow_redirects=True,
                    proxies=req_prox,
                    timeout=(15, 45),
                    stream=True,
                ) as resp:
                    if resp.status_code not in (200, 206):
                        raise RuntimeError(f"HTTP {resp.status_code}")
                    buf = bytearray()
                    for blk in resp.iter_content(chunk_size=1024 * 1024):
                        if blk:
                            buf.extend(blk)
                    if len(buf) != expected:
                        raise RuntimeError(f"Short read {len(buf)} != {expected}")
                    with open(tmp, "r+b") as f:
                        f.seek(start)
                        f.write(buf)
                    return expected
            except Exception as e:
                print(f"  [retry {attempt}/19] chunk {idx}: {e}", flush=True)
                if attempt == 19:
                    raise RuntimeError(f"Chunk {idx} failed: {e}") from e
                time.sleep(min(attempt * 2, 10))
        return expected

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch_chunk, i): i for i in pending}
        for fut in as_completed(futs):
            idx = futs[fut]
            nbytes = fut.result()
            with lock:
                done_chunks.add(idx)
                session_bytes += nbytes
                now = time.time()
                if len(done_chunks) % 4 == 0 or (now - last_log[0]) > 15:
                    state_file.write_text(
                        json.dumps({"total_size": total_size, "chunk_size": CHUNK_SIZE, "done": sorted(done_chunks)}),
                        encoding="utf-8",
                    )
                    pct = min(100.0, len(done_chunks) * 100.0 / num_chunks)
                    spd = session_bytes / max(now - t0, 0.1) / 1e6
                    print(f"  {dst.name}: {pct:.1f}% ({len(done_chunks)}/{num_chunks} chunks, {spd:.1f} MB/s)", flush=True)
                    last_log[0] = now

    if not verify_header(tmp):
        raise RuntimeError(f"Header verification failed for {dst.name}")
    os.replace(tmp, dst)
    if state_file.exists():
        state_file.unlink()
    dt = time.time() - t0
    print(f"DONE {dst.name} ({total_size/1e6:.1f} MB in {dt:.0f}s, verified)", flush=True)


def main() -> int:
    for rel_path, dst, min_bytes in FILES:
        download_file(rel_path, dst, min_bytes)
    print("=== ALL WAN 2.2 MODELS VERIFIED READY ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

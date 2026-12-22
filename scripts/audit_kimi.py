"""Quantitative audit for Kimi-chan (kimi-moon) step04 VP9-Alpha animations on HP Workstation."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

ROOT = Path(r"D:\ElseProj\WAN")
STEP04 = ROOT / "kimi" / "step04"
FFMPEG = str(ROOT / "tools" / "ffmpeg" / "bin" / "ffmpeg.exe")
W, H, FPS = 640, 360, 24.0


def audit_clip(webm: Path) -> dict:
    raw = subprocess.check_output([
        FFMPEG, "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9",
        "-i", str(webm), "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    fsize = W * H * 4
    n = len(raw) // fsize
    arr = np.frombuffer(raw, np.uint8).reshape(n, H, W, 4)

    def metrics(frame: np.ndarray) -> tuple[int, float]:
        ys, _ = np.where(frame[:, :, 3] > 20)
        y_bot = int(ys.max()) if len(ys) else -1
        mask = frame[:, :, 3] > 200
        lum = float(frame[mask, :3].mean()) if mask.sum() else 0.0
        return y_bot, lum

    y0, l0 = metrics(arr[0])
    yL, lL = metrics(arr[-1])
    dlum = lL - l0
    name = webm.stem
    y_ok = (328 <= y0 <= 332) and ((280 <= yL <= 325) if name == "drag" else (328 <= yL <= 332))
    lum_ok = abs(dlum) <= 2.5
    return {
        "name": name,
        "frames": n,
        "sec": round(n / FPS, 2),
        "kb": round(webm.stat().st_size / 1000.0, 1),
        "y0": y0,
        "yL": yL,
        "dLum": round(dlum, 2),
        "ok": y_ok and lum_ok,
    }


def main() -> int:
    webms = sorted(STEP04.glob("*.webm"))
    print(f"Auditing {len(webms)} Kimi step04 clips in {STEP04}...\n")
    print(f"{'clip':<16} {'frames':>6} {'sec':>6} {'KB':>7} {'y0':>5} {'yL':>5} {'dLum':>7}  status")
    print("-" * 68)
    fails = 0
    for w in webms:
        r = audit_clip(w)
        st = "PASS" if r["ok"] else "WARN"
        if not r["ok"]:
            fails += 1
        print(
            f"{r['name']:<16} {r['frames']:>6} {r['sec']:>6.2f} {r['kb']:>7.1f} "
            f"{r['y0']:>5} {r['yL']:>5} {r['dLum']:>+7.2f}  {st}"
        )
    print("-" * 68)
    print(f"Total: {len(webms)} clips, {fails} warnings.")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())

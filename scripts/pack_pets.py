"""Validate and package each AI-girl pack under packs/<id>/ into standalone drop-in .zip files in dist/.

dsh-pet native import contract ($DSH_HOME/dsh-pet/pet/):
  - <prefix>-config.json (or .jsonc)
  - <prefix>-animation/*.webm  (all animations referenced in config must exist)
  - <prefix>-avatar.png        (optional, auto-loaded by /logo?root=<prefix>)
  - <prefix>-character.png     (optional reference sheet)
  - <prefix>-memes/            (optional character-specific memes)

Codex Desktop Pets contract (~/.codex/pets/<id>/):
  - pet.json
  - <spritesheetPath> (e.g. spritesheet_calm.webp)
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKS_DIR = REPO_ROOT / "packs"
DIST_DIR = REPO_ROOT / "dist"


def collect_referenced_anims(cfg: dict) -> set[str]:
    anims = cfg.get("animations", {})
    names: set[str] = set()

    def add_val(v) -> None:
        if isinstance(v, str) and v.strip():
            names.add(v.strip())
        elif isinstance(v, list):
            for x in v:
                add_val(x)

    for key in ("idle", "turn", "drag", "clicks", "impacts"):
        add_val(anims.get(key))

    for act in anims.get("moves", {}).get("actions", []):
        if isinstance(act, dict):
            add_val(act.get("name"))
        else:
            add_val(act)

    for cat in anims.get("categories", []):
        if isinstance(cat, dict):
            add_val(cat.get("actions"))

    for ev_val in anims.get("events", {}).values():
        add_val(ev_val)

    for slp in anims.get("sleep", []):
        if isinstance(slp, dict):
            for k in ("start", "loop", "end"):
                add_val(slp.get(k))

    return names


def validate_dsh_pet_pack(pack_id: str, dsh_dir: Path) -> str:
    cfg_files = [p for p in dsh_dir.iterdir() if p.is_file() and re.match(r"^.+?-config\.jsonc?$", p.name)]
    if len(cfg_files) != 1:
        raise ValueError(f"{pack_id}: expected exactly 1 <prefix>-config.json(c) in {dsh_dir}, found {cfg_files}")

    cfg_path = cfg_files[0]
    prefix = re.sub(r"-config\.jsonc?$", "", cfg_path.name)
    anim_dir = dsh_dir / f"{prefix}-animation"
    if not anim_dir.is_dir():
        raise ValueError(f"{pack_id}: missing required animation directory {anim_dir}")

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    referenced = collect_referenced_anims(cfg)
    existing = {p.stem for p in anim_dir.glob("*.webm")}
    missing = sorted(referenced - existing)
    if missing:
        raise ValueError(f"{pack_id}: config references missing .webm files: {missing}")

    # Guard against idle-in-events deadlock
    idle_set = set(cfg.get("animations", {}).get("idle", []))
    event_names: set[str] = set()
    for ev_val in cfg.get("animations", {}).get("events", {}).values():
        if isinstance(ev_val, list):
            for item in ev_val:
                if isinstance(item, str):
                    event_names.add(item)
                elif isinstance(item, list):
                    event_names.update(x for x in item if isinstance(x, str))
    overlap = idle_set & event_names
    if overlap:
        raise ValueError(f"{pack_id}: idle animation(s) {overlap} must NOT appear in animations.events (causes deadlock)")

    # Verify weight balance = 100
    aw = cfg.get("animationWeights", {})
    cat_sum = sum(c.get("weight", 0) for c in cfg.get("animations", {}).get("categories", []))
    total_w = aw.get("idle", 0) + aw.get("turn", 0) + aw.get("move", 0) + cat_sum
    if total_w != 100:
        raise ValueError(f"{pack_id}: animationWeights + categories weights must sum to 100 (got {total_w})")

    print(f"  [OK] dsh-pet/{prefix}: {len(existing)} webms, weights=100, zero deadlock", flush=True)
    return prefix


def zip_directory_contents(src_dir: Path, out_zip: Path) -> None:
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(src_dir.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(src_dir).as_posix()
                zf.write(file_path, arcname)


def main() -> int:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []

    for pack_dir in sorted(p for p in PACKS_DIR.iterdir() if p.is_dir()):
        pack_id = pack_dir.name
        print(f"Checking pack: {pack_id}", flush=True)

        dsh_dir = pack_dir / "dsh-pet"
        if dsh_dir.is_dir():
            prefix = validate_dsh_pet_pack(pack_id, dsh_dir)
            out_zip = DIST_DIR / f"dsh-pet-{prefix}.zip"
            zip_directory_contents(dsh_dir, out_zip)
            print(f"  -> Packaged {out_zip.name} ({out_zip.stat().st_size / 1e6:.2f} MB)", flush=True)
            built.append(out_zip)

        codex_dir = pack_dir / "codex-pet"
        if codex_dir.is_dir():
            manifest = json.loads((codex_dir / "pet.json").read_text(encoding="utf-8"))
            sheet_file = codex_dir / manifest["spritesheetPath"]
            if not sheet_file.is_file():
                raise ValueError(f"{pack_id}: missing codex spritesheet {sheet_file}")
            out_zip = DIST_DIR / f"codex-pet-{manifest['id']}.zip"
            zip_directory_contents(codex_dir, out_zip)
            print(f"  -> Packaged {out_zip.name} ({out_zip.stat().st_size / 1e6:.2f} MB)", flush=True)
            built.append(out_zip)

    print(f"\nDone! Built {len(built)} release package(s) in {DIST_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

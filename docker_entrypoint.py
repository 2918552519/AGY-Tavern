#!/usr/bin/env python3
"""Zero-data-loss startup entrypoint for Railway / Docker persistent volume deployments.

Mounts a persistent volume at `/app/data` while keeping repository built-in assets in
`/app/data_seed`. On every container boot or GitHub redeploy:
- User personal files (api_config.json, config.json, directives.json, sessions/, custom
  personas/characters/lorebooks/scenarios) are NEVER overwritten or deleted.
- New or updated built-in assets from `/app/data_seed` are automatically synced into
  `/app/data` (only updating an existing file if the user has not customized it).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
SEED_DIR = APP_DIR / "data_seed"
DATA_DIR = APP_DIR / "data"
MANIFEST_PATH = DATA_DIR / ".seed_manifest.json"

REQUIRED_DIRS = (
    "characters",
    "lorebooks",
    "scenarios",
    "personas",
    "presets",
    "novels",
    "sessions",
    "avatars",
    "backgrounds",
    "logs",
)

# Files owned exclusively by the user at runtime (never overwritten once present)
USER_PRIVATE_FILES = {
    "api_config.json",
    "config.json",
    "directives.json",
    "ext_config.json",
    "ext_engines.json",
    "image_api_config.json",
    "image_sources.json",
    "voice_pack.json",
}

# Directories whose files are purely user runtime data (never touched by seed sync)
USER_RUNTIME_DIRS = {"sessions", "accounts", "logs", "voice_cache_ext", "sfx", "cg", "drafts"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sync_seed_to_data(seed_dir: Path = SEED_DIR, data_dir: Path = DATA_DIR) -> dict[str, int]:
    data_dir.mkdir(parents=True, exist_ok=True)
    for d in REQUIRED_DIRS:
        (data_dir / d).mkdir(parents=True, exist_ok=True)

    if not seed_dir.is_dir():
        return {"added": 0, "updated": 0, "preserved": 0}

    manifest_path = data_dir / ".seed_manifest.json"
    prev_manifest: dict[str, str] = {}
    if manifest_path.is_file():
        try:
            obj = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                prev_manifest = {str(k): str(v) for k, v in obj.items()}
        except Exception:
            prev_manifest = {}

    next_manifest = dict(prev_manifest)
    stats = {"added": 0, "updated": 0, "preserved": 0}

    for src in sorted(seed_dir.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(seed_dir)
        rel_key = rel.as_posix()
        top = rel.parts[0]
        if top in USER_RUNTIME_DIRS or rel.name == ".gitkeep":
            continue
        if len(rel.parts) == 1 and rel.name in USER_PRIVATE_FILES:
            continue

        dst = data_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        src_hash = _sha256(src)

        # Always keep *.default.json templates up to date
        if len(rel.parts) == 1 and rel.name.endswith(".default.json"):
            shutil.copy2(src, dst)
            next_manifest[rel_key] = src_hash
            stats["updated"] += 1
            continue

        if not dst.exists():
            shutil.copy2(src, dst)
            next_manifest[rel_key] = src_hash
            stats["added"] += 1
            continue

        # File exists: update ONLY if it was previously installed from seed and unmodified by user
        prev_hash = prev_manifest.get(rel_key)
        dst_hash = _sha256(dst)
        if prev_hash and dst_hash == prev_hash and src_hash != prev_hash:
            shutil.copy2(src, dst)
            next_manifest[rel_key] = src_hash
            stats["updated"] += 1
        else:
            if not prev_hash and dst_hash == src_hash:
                next_manifest[rel_key] = src_hash
            stats["preserved"] += 1

    try:
        tmp = manifest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(next_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(manifest_path)
    except Exception as exc:
        print(f"[entrypoint] Warning: could not write seed manifest: {exc}", flush=True)

    return stats


def main() -> None:
    stats = sync_seed_to_data()
    print(
        f"[entrypoint] Persistent data sync complete: "
        f"added={stats['added']}, updated={stats['updated']}, preserved={stats['preserved']}",
        flush=True,
    )
    port = str(os.environ.get("PORT") or "7860").strip()
    if not port.isdigit():
        port = "7860"
    os.execv(
        sys.executable,
        [sys.executable, "-u", str(APP_DIR / "web_ui.py"), "--cloud", "--port", port],
    )


if __name__ == "__main__":
    main()

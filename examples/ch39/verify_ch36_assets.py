"""Read-only S1 build-and-lock verifier for Ch36 reference assets and manifest (Ch39 CD gate).

Checks `examples/ch36/asset_inventory.json` SHA-256 digests and `run_manifest.toml` input
integrity without mutating or re-sealing any baseline files. Exits 0 on pass, 2 on drift.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tomllib

REPO_ROOT = Path(__file__).resolve().parents[2]
CH36_ROOT = REPO_ROOT / "examples" / "ch36"
CH36_SRC = CH36_ROOT / "src"
if str(CH36_SRC) not in sys.path:
    sys.path.insert(0, str(CH36_SRC))

from book_reference.cli import verify_inventory  # noqa: E402
from book_reference.contracts import Rejected  # noqa: E402


def verify_ch36_readonly(ch36_root: Path = CH36_ROOT) -> dict:
    """Verify Ch36 sealed asset SHA-256 inventory and manifest inputs in read-only mode."""
    assets = verify_inventory(ch36_root)
    manifest = tomllib.loads((ch36_root / "run_manifest.toml").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "reference-demo-1":
        raise Rejected("manifest_schema_version")
    for key, rel in manifest.get("inputs", {}).items():
        target = (ch36_root / rel).resolve()
        if not target.is_relative_to((ch36_root / "fixtures").resolve()) or not target.is_file():
            raise Rejected(f"missing_manifest_input:{key}")
    return {
        "verified": True,
        "baseline_id": manifest.get("baseline_id"),
        "asset_count": len(assets),
        "manifest_schema": manifest["schema_version"],
    }


def main() -> int:
    try:
        report = verify_ch36_readonly(CH36_ROOT)
        print(json.dumps(report, ensure_ascii=False))
        return 0
    except (Rejected, FileNotFoundError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"REJECTED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

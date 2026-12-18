"""The client modpacks under `modpacks/`: do the hashes packwiz recorded still hold.

packwiz-installer checks `pack.toml`'s hash of `index.toml`, and `index.toml`'s
hash of every metafile, before it installs anything. A hand edit without
`packwiz refresh` leaves one of them stale, and the symptom is a launcher that
refuses the pack on the player's machine - a long way from the commit.
"""

from __future__ import annotations

import hashlib
import tomllib
from pathlib import Path

import pytest

MODPACKS = Path(__file__).parent.parent / "modpacks"
PACKS = sorted(p.parent for p in MODPACKS.glob("*/pack/pack.toml"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("pack", PACKS, ids=[p.parent.name for p in PACKS])
def test_index_hash_is_current(pack: Path) -> None:
    meta = tomllib.loads((pack / "pack.toml").read_text())
    assert meta["index"]["hash-format"] == "sha256"
    index = pack / meta["index"]["file"]
    assert _sha256(index) == meta["index"]["hash"], (
        f"{pack}: pack.toml's index hash is stale - run `packwiz refresh`"
    )


@pytest.mark.parametrize("pack", PACKS, ids=[p.parent.name for p in PACKS])
def test_every_metafile_hash_is_current(pack: Path) -> None:
    index = tomllib.loads((pack / "index.toml").read_text())
    assert index["hash-format"] == "sha256"
    listed = {entry["file"]: entry["hash"] for entry in index.get("files", [])}
    assert listed, f"{pack}: index.toml lists no files"
    stale = [name for name, digest in listed.items() if _sha256(pack / name) != digest]
    assert not stale, f"{pack}: stale hashes for {stale} - run `packwiz refresh`"

    on_disk = {str(p.relative_to(pack)) for p in pack.rglob("*.pw.toml")}
    unlisted = sorted(on_disk - listed.keys())
    assert not unlisted, f"{pack}: metafiles missing from index.toml: {unlisted}"

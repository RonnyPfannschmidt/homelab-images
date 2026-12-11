"""The apt-index handling in `tools/claude-desktop-rpm/build.py`.

The tool installs a root-owned binary with a setuid sandbox on the strength of
these checks, and none of them can be exercised against the live repository in
CI without downloading 180 MB. So the parsing and the refusals are held here,
offline.
"""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

TOOL = REPO_ROOT / "tools" / "claude-desktop-rpm" / "build.py"


def load_tool() -> Any:
    spec = importlib.util.spec_from_file_location("claude_desktop_rpm_build", TOOL)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


build = load_tool()

PACKAGES = """\
Package: claude-desktop
Version: 1.17180.0
Architecture: amd64
Depends: libgtk-3-0,
 libnss3
Filename: pool/main/c/claude-desktop/claude-desktop_1.17180.0_amd64.deb
Size: 10
SHA256: aaaa

Package: claude-desktop
Version: 2.9.0
Architecture: amd64
Filename: pool/main/c/claude-desktop/claude-desktop_2.9.0_amd64.deb
Size: 30
SHA256: cccc

Package: claude-desktop
Version: 2.10.0
Architecture: amd64
Filename: pool/main/c/claude-desktop/claude-desktop_2.10.0_amd64.deb
Size: 20
SHA256: bbbb

Package: something-else
Version: 9.0.0
Filename: pool/main/s/something-else/something-else_9.0.0_amd64.deb
Size: 1
SHA256: dddd
"""

RELEASE = """\
Origin: Anthropic
Suite: stable
SHA256:
 1111 53580 main/binary-amd64/Packages
 2222 6306 main/binary-amd64/Packages.gz
 3333 54180 main/binary-arm64/Packages
"""


def test_newest_version_is_chosen_numerically_not_lexically() -> None:
    assert build.select_entry(PACKAGES, None).version == "2.10.0"


def test_a_requested_version_is_chosen_with_its_own_hash() -> None:
    entry = build.select_entry(PACKAGES, "1.17180.0")
    assert (entry.sha256, entry.size) == ("aaaa", 10)


def test_a_version_absent_from_the_index_stops_the_build() -> None:
    with pytest.raises(SystemExit, match="3.0.0 is not in the repository index"):
        build.select_entry(PACKAGES, "3.0.0")


def test_other_packages_in_the_index_are_ignored() -> None:
    assert build.select_entry(PACKAGES, None).filename.startswith("pool/main/c/claude-desktop/")


def test_continuation_lines_stay_with_their_field() -> None:
    (first, *_) = build.parse_stanzas(PACKAGES)
    assert first["Depends"] == "libgtk-3-0,\nlibnss3"


def test_a_version_that_is_not_dotted_integers_is_refused() -> None:
    # dpkg would order 2.0~rc1 before 2.0; a tuple-of-ints sort cannot.
    with pytest.raises(ValueError, match="refusing to guess"):
        build.version_key("2.0~rc1")


def test_the_index_hash_comes_from_the_exact_path() -> None:
    assert build.index_sha256(RELEASE, "main/binary-arm64/Packages") == "3333"


def test_an_index_the_release_does_not_list_is_refused() -> None:
    with pytest.raises(build.VerificationError, match="no SHA256"):
        build.index_sha256(RELEASE, "main/binary-riscv64/Packages")


def test_a_tampered_download_is_refused() -> None:
    expected = hashlib.sha256(b"genuine").hexdigest()
    with pytest.raises(build.VerificationError, match="sha256"):
        build.check_sha256(b"tampered", expected, "the deb")


@pytest.mark.skipif(shutil.which("gpg") is None, reason="needs gpg")
def test_the_pinned_key_file_is_the_key_anthropic_publishes() -> None:
    shown = subprocess.run(
        ["gpg", "--show-keys", "--with-colons", str(build.KEYRING)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    fingerprints = [line.split(":")[9] for line in shown.splitlines() if line.startswith("fpr:")]
    assert fingerprints == [build.SIGNING_FINGERPRINT]


needs_gpg = pytest.mark.skipif(
    shutil.which("gpg") is None or shutil.which("gpgv") is None, reason="needs gpg and gpgv"
)


@pytest.fixture
def throwaway_key(tmp_path: Path) -> tuple[Path, str]:
    """A fresh signing key: its gpg home and its fingerprint."""
    home = tmp_path / "gnupg"
    home.mkdir(mode=0o700)
    gpg = ["gpg", "--homedir", str(home), "--batch", "--passphrase", ""]
    subprocess.run(
        [*gpg, "--quick-gen-key", "test <test@example.invalid>", "ed25519", "sign"],
        check=True,
        capture_output=True,
    )
    shown = subprocess.run(
        [*gpg, "--list-keys", "--with-colons"], check=True, capture_output=True, text=True
    ).stdout
    (fingerprint,) = [line.split(":")[9] for line in shown.splitlines() if line.startswith("fpr:")]
    return home, fingerprint


def detached_signature(home: Path, data: bytes) -> bytes:
    return subprocess.run(
        ["gpg", "--homedir", str(home), "--batch", "--detach-sign", "--output", "-"],
        input=data,
        check=True,
        capture_output=True,
    ).stdout


@pytest.fixture
def pinned_throwaway_key(
    throwaway_key: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Pin the throwaway key in place of Anthropic's, as the tool would pin theirs."""
    home, fingerprint = throwaway_key
    keyring = tmp_path / "pinned.asc"
    keyring.write_bytes(
        subprocess.run(
            ["gpg", "--homedir", str(home), "--armor", "--export", fingerprint],
            check=True,
            capture_output=True,
        ).stdout
    )
    monkeypatch.setattr(build, "KEYRING", keyring)
    monkeypatch.setattr(build, "SIGNING_FINGERPRINT", fingerprint)
    return home


@needs_gpg
def test_a_release_without_a_signature_is_refused() -> None:
    with pytest.raises(build.VerificationError, match="not validly signed"):
        build.verify_release(RELEASE.encode(), b"")


@needs_gpg
def test_a_release_signed_by_another_key_is_refused(throwaway_key: tuple[Path, str]) -> None:
    home, _ = throwaway_key
    release = RELEASE.encode()
    with pytest.raises(build.VerificationError, match="not validly signed"):
        build.verify_release(release, detached_signature(home, release))


@needs_gpg
def test_a_release_signed_by_the_pinned_key_is_read(pinned_throwaway_key: Path) -> None:
    release = RELEASE.encode()
    signature = detached_signature(pinned_throwaway_key, release)
    assert build.verify_release(release, signature) == RELEASE


@needs_gpg
def test_a_release_altered_after_signing_is_refused(pinned_throwaway_key: Path) -> None:
    signature = detached_signature(pinned_throwaway_key, RELEASE.encode())
    altered = RELEASE.replace("1111", "9999").encode()
    with pytest.raises(build.VerificationError, match="not validly signed"):
        build.verify_release(altered, signature)


def ar_member(name: bytes, mtime: int, data: bytes) -> bytes:
    header = (
        name.ljust(16)
        + str(mtime).encode().ljust(12)
        + b"0".ljust(6)
        + b"0".ljust(6)
        + b"100644".ljust(8)
        + str(len(data)).encode().ljust(10)
        + b"`\n"
    )
    return header + data + b"\n" * (len(data) % 2)


def test_the_build_date_is_the_data_members_mtime(tmp_path: Path) -> None:
    # An odd-length member before it checks the ar padding is skipped correctly.
    deb = tmp_path / "x.deb"
    deb.write_bytes(
        b"!<arch>\n"
        + ar_member(b"debian-binary", 1, b"2.0\n")
        + ar_member(b"control.tar.xz", 2, b"odd")
        + ar_member(b"data.tar.xz", 1791365405, b"payload")
    )
    assert build.deb_epoch(deb) == 1791365405


def test_a_file_that_is_not_a_deb_has_no_build_date(tmp_path: Path) -> None:
    deb = tmp_path / "x.deb"
    deb.write_bytes(b"PK\x03\x04 not an ar archive")
    with pytest.raises(build.VerificationError, match="not an ar archive"):
        build.deb_epoch(deb)

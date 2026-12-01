"""Identity checks for the Windows AC Gallery and Showcase release packages."""
from __future__ import annotations

import hashlib
import json
import re
import stat
from pathlib import Path, PurePosixPath

LOCK_NAME = "ac-release.json"
SCHEMA = "ag-examples.ac-release/1"


class ReleaseError(ValueError):
    pass


def sha256(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            result.update(chunk)
    return result.hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReleaseError(f"AC release cannot read {path}: {error}") from error
    if not isinstance(value, dict):
        raise ReleaseError(f"AC release requires an object in {path}")
    return value


def load(path: Path, kind: str) -> tuple[Path, dict]:
    root = path.absolute().parent
    lock = read_json(regular_file(root, path.name))
    if (lock.get("schema") != SCHEMA or lock.get("kind") != kind
            or lock.get("target") != "windows-x86_64"
            or not isinstance(lock.get("products"), dict) or not lock["products"]):
        raise ReleaseError(f"invalid Windows AC {kind} release lock: {path}")
    versions = lock.get("revisions")
    if not isinstance(versions, dict) or any(
        not re.fullmatch(r"[0-9a-f]{40}", str(versions.get(owner, "")))
        for owner in ("auto-lang", "auto-ui", "age-examples")
    ):
        raise ReleaseError("AC release must bind all three source revisions")
    digest(lock.get("runner_sha256"), "runner")
    return root, lock


def relative_path(value: object) -> PurePosixPath:
    if not isinstance(value, str):
        raise ReleaseError("AC release file path is required")
    parts = value.split("/")
    if any(part in ("", ".", "..") or "\\" in part or ":" in part for part in parts):
        raise ReleaseError(f"AC release path is not a relative file: {value!r}")
    return PurePosixPath(value)


def regular_file(root: Path, name: object) -> Path:
    path = root
    try:
        for part in relative_path(name).parts:
            path = path / part
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ReleaseError(f"AC release path contains a link: {path}")
        if not stat.S_ISREG(info.st_mode):
            raise ReleaseError(f"AC release file is not regular: {path}")
    except OSError as error:
        raise ReleaseError(f"AC release file is unavailable: {path}") from error
    return path


def digest(value: object, label: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ReleaseError(f"invalid AC release {label} SHA-256")
    return value


def verify(path: Path, expected: object, label: str) -> None:
    expected = digest(expected, label)
    try:
        actual = sha256(path)
    except OSError as error:
        raise ReleaseError(f"AC release cannot read {label}: {path}") from error
    if actual != expected:
        raise ReleaseError(f"AC release {label} identity mismatch: {path}")


def product(lock: dict, entry: str, variant: str, modes: tuple[str, ...]) -> dict:
    variants = lock["products"].get(entry)
    row = variants.get(variant) if isinstance(variants, dict) else None
    if not isinstance(row, dict) or row.get("mode") not in modes:
        raise ReleaseError(f"AC release has no matching product {entry}/{variant}")
    return row


def gallery_inputs(row: dict, scene: Path, behavior: Path | None) -> None:
    verify(scene, row.get("scene_sha256"), "scene")
    if behavior is not None:
        verify(behavior, row.get("behavior_sha256"), "behavior")
    elif row.get("behavior_sha256") is not None:
        raise ReleaseError("AC release declares behavior outside the selected product")
    if row["mode"] == "static" and behavior is not None:
        raise ReleaseError("AC static product cannot use a temporary behavior")


def module_files(root: Path, row: dict) -> list[tuple[Path, str]]:
    mode = row["mode"]
    stem = row.get("entry_module") if mode == "static" else "world"
    if not isinstance(stem, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", stem):
        raise ReleaseError("AC release has no valid module entry")
    directory = relative_path(row.get("module_dir"))
    if directory.parts[0] != "ac" or len(directory.parts) < 2:
        raise ReleaseError("AC release module directory must be under ac/")
    dll_name = f"{stem}.acmod.dll"
    receipt_name = f"{stem}.acmod.json"
    payloads = []
    for name, field in ((dll_name, "dll_sha256"), (receipt_name, "receipt_sha256")):
        relative = (directory / name).as_posix()
        path = regular_file(root, relative)
        verify(path, row.get(field), name)
        payloads.append((path, relative))
    receipt = read_json(payloads[1][0])
    image = receipt.get("module")
    if (not isinstance(image, dict) or image.get("sha256") != row["dll_sha256"]
            or image.get("file", image.get("path")) != dll_name):
        raise ReleaseError(f"AC release receipt does not bind {dll_name}")
    if mode == "static":
        if receipt.get("entry") != f"app::{stem}":
            raise ReleaseError(f"AC static receipt does not bind entry {stem}")
        name = (directory / f"{stem}.ac-assets.json").as_posix()
        path = regular_file(root, name)
        verify(path, row.get("asset_manifest_sha256"), "asset manifest")
        manifest = read_json(path)
        if (manifest.get("abi") != "age.ac.assets/1"
                or manifest.get("module_sha256") != row["dll_sha256"]):
            raise ReleaseError("AC asset manifest does not bind the static module")
        payloads.append((path, name))
    elif receipt.get("world_abi") != "ac.generated-world/1":
        raise ReleaseError("AC release requires a generated-world receipt")
    return payloads


def lock_bytes(lock: dict) -> bytes:
    return (json.dumps(lock, indent=2, sort_keys=True) + "\n").encode("utf-8")

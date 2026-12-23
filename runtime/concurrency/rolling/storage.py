"""Lossless storage for a retired, non-winning rolling checkpoint trial.

The caller selects a single trial after it leaves Watch. No directory scans.
Gunzip individual files beside their originals to restore replay inputs.
"""

import ctypes
import errno
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1] / "control-checks/experiments"
OUTPUT = "profile/script-output/"
BULKY = (
    "plan.jsonl",
    "mods/one-engineer_1.0.0/route.lua",
    "console.log",
    "profile/factorio-current.log",
    OUTPUT + "decision.txt",
    OUTPUT + "machines.jsonl",
    OUTPUT + "route.jsonl",
    OUTPUT + "flows.jsonl",
)


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _stamp(path):
    info = path.stat()
    _require(path.resolve() == path and stat.S_ISREG(info.st_mode), "Unsafe path")
    return info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _read(path):
    _stamp(path)
    return json.loads(path.read_bytes())


def _digest(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(128 * 1024), b""):
        digest.update(block)
    return digest


def _sha(path):
    with path.open("rb") as f:
        return _digest(f).hexdigest()


def _clone(source, target):
    """A CoW save is independently editable. Keep the existing copy elsewhere."""
    if sys.platform != "darwin":
        return False
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.clonefile(os.fsencode(source), os.fsencode(target), 0) == 0:
        return True
    code = ctypes.get_errno()
    if code in (errno.ENOTSUP, errno.EXDEV, errno.EINVAL):
        return False
    raise OSError(code, os.strerror(code))


def _pack(raw, staged):
    digest = hashlib.sha256()
    with raw.open("rb") as src, gzip.open(staged, "wb", compresslevel=3) as dst:
        for chunk in iter(lambda: src.read(128 * 1024), b""):
            digest.update(chunk)
            dst.write(chunk)
    with gzip.open(staged, "rb") as check:
        _require(
            _digest(check).digest() == digest.digest(),
            "Compressed copy failed verification",
        )
    return digest.hexdigest()


def compact(folder: Path, name: str, checkpoint: Path) -> dict:
    """Retain score inputs, metadata and evidence. Never operate on the source save."""
    folder, checkpoint = (Path(os.path.abspath(p)) for p in (folder, checkpoint))
    _require(
        folder.parent == ROOT
        and folder.resolve() == folder
        and re.fullmatch(r"checkpoint-[a-zA-Z0-9_-]+", folder.name)
        and re.fullmatch(r"loop-[a-zA-Z0-9._-]+", name),
        "Not a loop trial",
    )
    _require(
        checkpoint.resolve() == checkpoint and checkpoint != folder, "Bad checkpoint"
    )
    receipt = folder / "supply-result.json"
    _stamp(receipt)
    with receipt.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = json.load(lock)
        meta = _read(folder / "metadata.json")
        _require(
            meta.get("name") == name
            and result.get("id") == folder.name
            and meta.get("mode") == "checkpoint practice"
            and meta.get("parent") == result.get("checkpoint") == checkpoint.name
            and result.get("state") in ("cut", "passed"),
            "Wrong or unfinished trial",
        )
        _require(
            not (
                result.get("continuous")
                or result.get("won")
                or result.get("finish")
                or result.get("measured", {}).get("launched")
            )
            and not any(
                os.path.lexists(folder / file)
                for file in (
                    "checkpoint.json",
                    "matches.json",
                    "flow-proof.json",
                    "from-start.json",
                    "decision-audit.json",
                    "finish-result.json",
                    OUTPUT + "ascent.jsonl",
                )
            ),
            "Protected evidence",
        )
        manifest = folder / "storage.json"
        if os.path.lexists(manifest):
            previous = _read(manifest)
            _require(
                previous.get("name") == name and previous.get("id") == folder.name,
                "Storage manifest mismatch",
            )
            return previous
        save, source = folder / "start.zip", checkpoint / "start.zip"
        stamps = {
            p: _stamp(p) for p in (save, source, receipt, folder / "metadata.json")
        }
        digest = _read(checkpoint / "checkpoint.json")["checkpoint"]
        _require(
            digest == meta.get("checkpoint") == _sha(source) == _sha(save)
            and not source.samefile(save),
            "Checkpoint mismatch",
        )
        expected = {
            "plan.jsonl": meta.get("route_source"),
            OUTPUT + "decision.txt": result.get("decision"),
        }
        files = {}
        # Publish only after all copies have passed their round-trip checks.
        with TemporaryDirectory(dir=folder, prefix=".pack-") as scratch:
            stage = Path(scratch)
            for key in BULKY:
                raw = folder / key
                if not os.path.lexists(raw):
                    _require(not expected.get(key), "Missing " + key)
                    continue
                stamps[raw] = _stamp(raw)
                _require(raw.stat().st_nlink == 1, "Linked input")
                _require(not os.path.lexists(folder / (key + ".gz")), "Archive exists")
                packed = stage / (raw.name + ".gz")
                sha = _pack(raw, packed)
                _require(
                    not expected.get(key) or expected[key] == sha, "Changed " + key
                )
                size = packed.stat().st_size
                if size < stamps[raw][1]:
                    files[key] = dict(sha256=sha, bytes=stamps[raw][1], gzip_bytes=size)
            clone = stage / "start.zip"
            cloned = _clone(source, clone)
            if cloned:
                _require(
                    not source.samefile(clone) and _sha(clone) == digest, "Bad clone"
                )
            report = dict(
                name=name,
                id=folder.name,
                checkpoint=checkpoint.name,
                checkpoint_sha256=digest,
                cloned=cloned,
                files=files,
                saved_bytes=sum(f["bytes"] - f["gzip_bytes"] for f in files.values()),
            )
            (stage / manifest.name).write_text(json.dumps(report, indent=2) + "\n")
            _require(
                all(_stamp(p) == old for p, old in stamps.items()),
                "Changed during storage",
            )
            for key in files:
                (stage / (Path(key).name + ".gz")).replace(folder / (key + ".gz"))
            if cloned:
                clone.replace(save)
            (stage / manifest.name).replace(manifest)
            for key in files:
                (folder / key).unlink()
            return report

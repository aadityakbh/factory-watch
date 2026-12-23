"""Package a pinned Factorio replay's initial world for isolated practice."""

import argparse
import json
import struct
import zlib
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile, ZipInfo


@dataclass(frozen=True)
class Reference:
    source_sha256: str
    init_sha256: str
    version: str
    map_header: tuple[int, int, int]  # seed, width, height


REFERENCES = {
    "jehor": Reference(
        "ff034f44b18eaad8e5db0ca9085df0164604f7f67e7f1d5eef6745785bc40063",
        "48014ddbd78e1bb5ff01cbb128fdad1c97aec36bf2150a1af4c45cbf380d7aed",
        "2.0.28",
        (1063559207, 433, 641),
    ),
    "zaspar": Reference(
        "0b99342464fa2377bc6b320fdebd76df041c79a95d3264d3e1f6fb8b2fea3197",
        "829c35a4f39dc192bd63dc54391171427b1677addf775f990651b750e5d83a6d",
        "2.0.77",
        (950356627, 2000000, 2000000),
    ),
}
SCENARIO = {
    "control.lua",
    "freeplay.lua",
    "description.json",
    "info.json",
    "victory.png",
    "victory-space-age.png",
}
BLOCK = 1 << 20


def read_source(source: Path, ref: Reference):
    # Check the exact bytes we will open before parsing or copying any script.
    with source.open("rb") as f:
        blob = f.read(8 * BLOCK)
    if sha256(blob).hexdigest() != ref.source_sha256:
        raise ValueError(
            "Source SHA-256 mismatch. Use the original, unmodified replay ZIP."
        )
    with ZipFile(BytesIO(blob)) as z:
        members = {path.split("/", 1)[-1]: path for path in z.namelist()}
        initial = z.read(members["level-init.dat"])
        files = {
            name: z.read(path)
            for name, path in members.items()
            if name in SCENARIO or name.startswith("locale/")
        }
    if sha256(initial).hexdigest() != ref.init_sha256:
        raise ValueError("Unexpected initial world")
    # Offsets apply only to the two historical files above.
    if initial[8] != 0 or struct.unpack_from("<III", initial, 475) != ref.map_header:
        raise ValueError("Unexpected map header")
    return initial, files


def build(name: str, initial: bytes, files: dict) -> bytes:
    # Let freeplay initialize from an empty persistent script registry.
    entries = dict(files)
    entries["script.dat"] = initial[:9] + struct.pack("<I", 0)
    entries["level.datmetadata"] = struct.pack("<Q", len(initial))
    blocks = []
    for offset in range(0, len(initial), BLOCK):
        key = f"level.dat{offset // BLOCK}"
        entries[key] = zlib.compress(initial[offset : offset + BLOCK], 1)
        blocks.append(key)

    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for key, data in sorted(entries.items()):
            info = ZipInfo(f"{name}/{key}")
            info.create_system = 3
            info.compress_type = (
                ZIP_STORED if key.startswith("level.dat") else ZIP_DEFLATED
            )
            z.writestr(info, data)

    # Check all member CRCs and the complete initial world before writing to disk.
    with ZipFile(buf) as z:
        if z.testzip() is not None:
            raise ValueError("Generated archive failed CRC checks")
        restored = b"".join(zlib.decompress(z.read(f"{name}/{key}")) for key in blocks)
        if restored != initial:
            raise ValueError("Initial world changed during packaging")
    return buf.getvalue()


def prepare(player: str, source: Path, out_dir: Path) -> dict:
    ref = REFERENCES[player]
    name = f"{player}-practice"
    initial, scenario = read_source(source, ref)
    blob = build(name, initial, scenario)
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{name}.zip"
    with dest.open("xb") as out:
        out.write(blob)
    return {
        "name": name,
        "category": "practice",
        "record_eligible": False,
        "source_version": ref.version,
        "source_sha256": ref.source_sha256,
        "raw_init_sha256": ref.init_sha256,
        "output": str(dest),
        "output_sha256": sha256(blob).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", choices=REFERENCES)
    parser.add_argument("source", type=Path, help="Unmodified original replay ZIP")
    parser.add_argument(
        "--out-dir", type=Path, required=True, help="Destination folder"
    )
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.player, args.source, args.out_dir), indent=2))
    except (ValueError, OSError, BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

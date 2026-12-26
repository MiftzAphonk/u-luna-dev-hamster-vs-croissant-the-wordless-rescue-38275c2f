"""Hamster vs. Croissant: The Wordless Rescue — make.fun entry.

A wordless comedy picture: a tiny determined hamster in a red rope
harness strains to drag an enormous flaky croissant across a cozy,
sunlit kitchen counter, leaving a trail of crumbs and butter behind.
No speech, captions, or lettering — the joke reads purely from the
scale contrast and the hamster's exaggerated effort.

This script validates the bundled entry.png (PNG signature, exactly
1024x1024, at most 1 MiB) and atomically copies it to /output/entry.png,
falling back to a local output/entry.png when /output is unavailable.
"""

import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "entry.png"
MAX_BYTES = 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate(path: Path) -> None:
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("entry.png does not start with the PNG signature")
    # IHDR is the first chunk: 8-byte signature, 4-byte length, "IHDR",
    # then width and height as big-endian uint32.
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("entry.png is missing its IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise ValueError(f"entry.png is {width}x{height}, expected 1024x1024")


def atomic_copy(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dest.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as tmp, source.open("rb") as src:
            shutil.copyfileobj(src, tmp)
            tmp.flush()
            os.fsync(tmp.fileno())
        if Path(tmp_name).stat().st_size != source.stat().st_size:
            raise OSError("copied file size does not match the source")
        os.chmod(tmp_name, 0o644)  # mkstemp is 0600; grader reads as another user
        os.replace(tmp_name, dest)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def main() -> int:
    if not SOURCE.is_file():
        print(f"missing {SOURCE}", file=sys.stderr)
        return 1
    try:
        validate(SOURCE)
    except (OSError, ValueError) as exc:
        print(f"invalid {SOURCE}: {exc}", file=sys.stderr)
        return 1
    dest = Path("/output/entry.png")
    try:
        atomic_copy(SOURCE, dest)
    except OSError:
        dest = HERE / "output" / "entry.png"
        atomic_copy(SOURCE, dest)
    print(f"wrote {dest} ({dest.stat().st_size} bytes, 1024x1024)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

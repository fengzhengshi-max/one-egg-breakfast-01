"""One Egg, One Legendary Breakfast — make.fun entry.

The finished plate is a photograph of a single-egg breakfast: one golden
fried egg with a runny yolk over toasted sourdough, mushrooms, spinach and
crispy potato hash, shot in warm morning light with steam rising. The
picture ships in this repository as entry.png; this entrypoint only checks
it against the bounty gate (a whole PNG or JPEG, at most 1 MiB and at most
1024 by 1024 pixels) and copies it to the output directory, using the
standard library only, so it runs in the grading sandbox with no network
and nothing installed. The copy is byte for byte identical on every run.
"""

import os
import shutil
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_BYTES = 1_048_576
MAX_SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def png_dimensions(data):
    """Read width and height out of a PNG IHDR chunk."""
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("PNG has no IHDR chunk where one belongs")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def jpeg_dimensions(data):
    """Walk JPEG markers until a start-of-frame block gives the size.

    Fill bytes (extra 0xFF bytes before a marker) are skipped, as a
    strict reader would, so files from any encoder parse the same way.
    """
    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("JPEG marker stream is broken")
        while pos + 1 < len(data) and data[pos + 1] == 0xFF:
            pos += 1
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("JPEG segment runs past the end of the file")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("JPEG has no start-of-frame block")


def measure(path):
    """Return (kind, size, width, height) for the shipped picture."""
    data = path.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"{path.name} is {len(data)} bytes, over the 1 MiB cap")
    if data[:8] == PNG_MAGIC:
        width, height = png_dimensions(data)
        kind = "PNG"
    elif data[:3] == JPEG_MAGIC:
        width, height = jpeg_dimensions(data)
        kind = "JPEG"
    else:
        raise ValueError(f"{path.name} is neither a PNG nor a JPEG")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"{path.name} is {width}x{height}, over the 1024 cap")
    return kind, len(data), width, height


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    src = HERE / "entry.png"
    kind, size, width, height = measure(src)
    dst = out_dir / "entry.png"
    shutil.copyfile(src, dst)
    print(f"wrote {dst} ({kind}, {size} bytes, {width}x{height})")


if __name__ == "__main__":
    main()

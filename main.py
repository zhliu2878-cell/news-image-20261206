#!/usr/bin/env python3
"""Deliver the news-image-20261206 poster.

Copies entry.png (the 1024x1024 Sunday news poster) into the output
directory and checks the file is a valid, well-formed PNG of the
required size before reporting success. Standard library only.
"""

import binascii
import hashlib
import os
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
MAX_BYTES = 1_048_576
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def check_crc(chunk_type, payload, stored_crc):
    wanted = binascii.crc32(chunk_type + payload) & 0xFFFFFFFF
    if wanted != stored_crc:
        fail("bad CRC in %s chunk" % chunk_type.decode("ascii", "replace"))


def validate_png(path):
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) > MAX_BYTES:
        fail("entry.png is %d bytes, over the 1 MiB limit" % len(data))
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        fail("entry.png is not a PNG file")
    pos = 8
    saw_ihdr = False
    saw_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        chunk_type = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            fail("truncated %s chunk" % chunk_type.decode("ascii", "replace"))
        payload = data[pos + 8:pos + 8 + length]
        stored_crc = struct.unpack(">I", data[pos + 8 + length:end])[0]
        check_crc(chunk_type, payload, stored_crc)
        if chunk_type == b"IHDR":
            if length != 13:
                fail("IHDR chunk has wrong length")
            width, height = struct.unpack(">II", payload[:8])
            if (width, height) != (1024, 1024):
                fail("image is %dx%d, expected 1024x1024" % (width, height))
            bit_depth = payload[8]
            color_type = payload[9]
            if bit_depth != 8:
                fail("image has bit depth %d, expected 8" % bit_depth)
            if color_type not in (2, 6):
                fail("image has color type %d, expected 2 (RGB) or 6 (RGBA)" % color_type)
            saw_ihdr = True
        elif chunk_type == b"IEND":
            if length != 0:
                fail("IEND chunk has wrong length")
            saw_iend = True
            pos = end
            break
        pos = end
    if not saw_ihdr:
        fail("missing IHDR chunk")
    if not saw_iend:
        fail("missing IEND chunk")
    if pos != len(data):
        fail("trailing data after IEND chunk")
    return data


def main():
    if not os.path.isfile(SOURCE):
        fail("entry.png not found next to main.py")
    data = validate_png(SOURCE)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SOURCE, target)
    with open(target, "rb") as handle:
        copied = handle.read()
    if copied != data:
        fail("copied file does not match entry.png")
    digest = hashlib.sha256(copied).hexdigest()
    print("wrote %s (%d bytes, sha256 %s)" % (target, len(copied), digest))


if __name__ == "__main__":
    main()

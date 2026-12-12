"""Draws the AsalAri icon (three honeycomb cells on a dark rounded square) into an .ico file.

Standard library only: each size is drawn with 4x4 supersampling and stored as a PNG inside the .ico.
Usage: python make_icon.py <out.ico>
"""

import struct
import sys
import zlib

import math

BG = (28, 20, 8)
HONEY = (240, 160, 32)  # honey amber, as in the CRM
WAX = (255, 214, 120)


def inside_rounded(x, y, x0, y0, x1, y1, r):
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def inside_hex(u, v, cx, cy, r):
    """Flat-topped regular hexagon of circumradius r."""
    dx, dy = abs(u - cx), abs(v - cy)
    h = r * math.sqrt(3) / 2
    return dy <= h and dx * math.sqrt(3) + dy <= math.sqrt(3) * r


def color_at(u, v):
    """u, v in 0..1 -> (r, g, b, a)."""
    if not inside_rounded(u, v, 0.02, 0.02, 0.98, 0.98, 0.22):
        return None
    # three cells: one on top, two below; filled ones are honey, the rim is wax
    for cx, cy, filled in ((0.5, 0.3, True), (0.31, 0.63, False), (0.69, 0.63, True)):
        if inside_hex(u, v, cx, cy, 0.2):
            inner = inside_hex(u, v, cx, cy, 0.14)
            if not inner:
                return WAX
            return HONEY if filled else BG
    return BG


def render(size, ss=4):
    rows = []
    for y in range(size):
        row = bytearray([0])  # PNG filter type: none
        for x in range(size):
            acc = [0, 0, 0, 0]
            for sy in range(ss):
                for sx in range(ss):
                    c = color_at((x + (sx + 0.5) / ss) / size, (y + (sy + 0.5) / ss) / size)
                    if c:
                        acc[0] += c[0]
                        acc[1] += c[1]
                        acc[2] += c[2]
                        acc[3] += 1
            n = acc[3]
            if n:
                row += bytes([acc[0] // n, acc[1] // n, acc[2] // n, 255 * n // (ss * ss)])
            else:
                row += bytes(4)
        rows.append(bytes(row))
    return png(size, b"".join(rows))


def png(size, raw):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def main(out):
    sizes = [16, 24, 32, 48, 64, 256]
    images = [render(s) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for s, data in zip(sizes, images):
        entries += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(out, "wb") as f:
        f.write(header + entries + b"".join(images))


if __name__ == "__main__":
    main(sys.argv[1])

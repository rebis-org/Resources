#!/usr/bin/env python3

import os
import struct
import sys
from itertools import starmap
from pathlib import Path
from typing import NamedTuple

MARKS = frozenset(map(ord, "、。，；：？！（）《》〈〉【】〔〕「」『』“”‘’—…·"))
FIXWORD = 1 << 16
SIZE = 16 * FIXWORD
DESIGN = 10 * FIXWORD
CMAP4 = 4
FULL = 0xFFFF
EXCLUDED = frozenset({0xFFFD, *range(0x20)})
PRE, VF_ID, FNT_DEF1, CHAR_DEF, POST = 247, 202, 243, 242, 248
FNT1, SET2 = 235, 129
TAG = b"docfp"

_HEADER = struct.Struct(f">BBB{len(TAG)}sIi")
_FONT = struct.Struct(">BBIIiBB")
_CHAR = struct.Struct(">BIIi")
_PACKET = struct.Struct(">BBBBB")


class MissingCmapError(Exception):
    __slots__ = ()


def _u16(data: bytes, at: int) -> int:
    return int.from_bytes(data[at : at + 2], "big")


class Segment(NamedTuple):
    start: int
    end: int
    delta: int
    base: int | None

    def gid(self, data: bytes, cp: int) -> int:
        if self.base is None:
            return (cp + self.delta) & FULL
        return _u16(data, self.base + 2 * cp)


def _segments(data: bytes, at: int, segs: int) -> list[Segment]:
    ends = struct.unpack_from(f">{segs}H", data, at)
    starts = struct.unpack_from(f">{segs}H", data, at + 2 * segs + 2)
    deltas = struct.unpack_from(f">{segs}h", data, at + 4 * segs + 2)
    offsets = struct.unpack_from(f">{segs}H", data, at + 6 * segs + 2)
    glyphs = at + 6 * segs + 2
    return [
        Segment(
            start, end, delta, glyphs + offset + 2 * (k - start) if offset else None
        )
        for k, (start, end, delta, offset) in enumerate(
            zip(starts, ends, deltas, offsets, strict=True)
        )
    ]


def _tables(data: bytes) -> dict[bytes, int]:
    count = _u16(data, 4)
    return {
        data[at : at + 4]: int.from_bytes(data[at + 8 : at + 12], "big")
        for at in range(12, 12 + 16 * count, 16)
    }


def _sub4(data: bytes, cmap: int) -> int:
    count = _u16(data, cmap + 2)
    for at in range(cmap + 4, cmap + 4 + 8 * count, 8):
        pid, eid, offset = struct.unpack_from(">HHI", data, at)
        if pid in {0, 3} and eid in {1, 3, 4, 10}:
            here = cmap + offset
            if _u16(data, here) == CMAP4:
                return here
    return -1


def codes(path: Path) -> frozenset[int]:
    data = path.read_bytes()
    table = _tables(data).get(b"cmap")
    sub = -1 if table is None else _sub4(data, table)
    if sub < 0:
        raise MissingCmapError(path)
    return frozenset(
        cp
        for seg in _segments(data, sub + 14, _u16(data, sub + 6) // 2)
        for cp in range(seg.start, seg.end + 1)
        if seg.gid(data, cp)
    )


def route(
    fang: frozenset[int], song: frozenset[int], marks: frozenset[int]
) -> dict[int, int]:
    return {
        cp: 1 if cp in song and (cp in marks or cp not in fang) else 0
        for cp in sorted((fang | song) - EXCLUDED)
    }


def _font(fid: int, name: str) -> bytes:
    raw = name.encode()
    return _FONT.pack(FNT_DEF1, fid, 0, SIZE, DESIGN, 0, len(raw)) + raw


def _char(cp: int, fid: int) -> bytes:
    packet = _PACKET.pack(FNT1, fid, SET2, cp >> 8, cp & 0xFF)
    return _CHAR.pack(CHAR_DEF, len(packet), cp, FIXWORD) + packet


def encode(dev: tuple[str, str], chars: dict[int, int]) -> bytes:
    head = b"".join((
        _HEADER.pack(PRE, VF_ID, len(TAG), TAG, 0, DESIGN),
        _font(0, dev[0]),
        _font(1, dev[1]),
    ))
    return head + b"".join(starmap(_char, chars.items())) + bytes((POST,))


def make(fang: Path, song: Path, dev: tuple[str, str]) -> bytes:
    return encode(dev, route(codes(fang), codes(song), MARKS))


if __name__ == "__main__":
    root = os.environ.get("TLDIST")
    if root is None:
        sys.exit("TLDIST is not set")
    base = Path(root) / "fonts/opentype/public/fandol"
    try:
        blob = make(
            base / "FandolFang-Regular.otf",
            base / "FandolSong-Regular.otf",
            ("docfs", "docst"),
        )
    except MissingCmapError as exc:
        sys.exit(f"{exc.args[0]}: no format {CMAP4} cmap")
    (Path(__file__).resolve().parent / "docfp.vf").write_bytes(blob)
    print(f"docfp.vf: {len(blob)} bytes, {len(MARKS)} marks")

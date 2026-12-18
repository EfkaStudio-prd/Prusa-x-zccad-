#!/usr/bin/env python3
"""Normalize SIGN STLs onto the Iguana 800 plate (bed 0..800 XY, Z0 floor).

- SIGN_Base: shift X+182.3 Y+110  -> X 10.0..354.6, Y 60.5..159.5, Z 0..25
- SIGN_Cover: shift X+566.84 Y+110 Z-16 -> X 394.5..739.1, Y 60.5..159.5, Z 0..24
Binary STL in, binary STL out. Geometry otherwise unchanged.
"""
import struct
import sys
from pathlib import Path

SRC = Path('/mnt/c/Users/Pongo/Downloads/SIGN_Complete')
DST = Path('/mnt/c/Users/Pongo/Downloads/SIGN_Complete/gcode_out/models')
DST.mkdir(parents=True, exist_ok=True)

def shift_stl(src: Path, dst: Path, dx: float, dy: float, dz: float):
    data = src.read_bytes()
    assert len(data) == 84 + struct.unpack_from('<I', data, 80)[0] * 50, f'{src}: not binary STL'
    tris = struct.unpack_from('<I', data, 80)[0]
    out = bytearray(data)
    for i in range(tris):
        off = 84 + i * 50 + 12  # skip normal
        vals = struct.unpack_from('<9f', data, off)
        shifted = [v + (dx, dy, dz)[k % 3] for k, v in enumerate(vals)]
        struct.pack_into('<9f', out, off, *shifted)
    dst.write_bytes(bytes(out))
    # verify bounds
    mn = [1e9]*3; mx = [-1e9]*3
    for i in range(tris):
        vals = struct.unpack_from('<9f', out, 84 + i * 50 + 12)
        for k in range(3):
            for j in range(3):
                v = vals[k*3+j]
                mn[j] = min(mn[j], v); mx[j] = max(mx[j], v)
    print(f'{dst.name}: tris {tris} | X {mn[0]:.1f}..{mx[0]:.1f} Y {mn[1]:.1f}..{mx[1]:.1f} Z {mn[2]:.1f}..{mx[2]:.1f}')
    assert mn[2] >= 0 and mx[2] <= 65 and mn[0] >= 5 and mx[0] <= 795 and mn[1] >= 5 and mx[1] <= 795, f'{dst.name}: outside bed'

shift_stl(SRC/'SIGN_Base.stl',  DST/'SIGN_Base_plate.stl',  182.3, 110, 0)
shift_stl(SRC/'SIGN_Cover.stl', DST/'SIGN_Cover_plate.stl', 566.84, 110, -16)
print('OK')

"""Build plain 1 MB-space images (address 0 = file offset 0) from Roland's Zip update for the VS-880 (v3.205).

.VR8 = u32 load address, u32 end address, raw data.  $SYSPRO0 holds the boot block + 3.20A, $SYSPROB the 3.20B OS.
usage: python -I tools/images.py <folder with the .VR8 files> <out folder>   ->  v3205a.bin, v3205b.bin
"""
import os, struct, sys


def vr8(path):
    b = open(path, 'rb').read()
    start, end = struct.unpack('>II', b[:8])
    assert len(b) - 8 == end - start, path
    return start, b[8:]


if __name__ == '__main__':
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    z, full = vr8(os.path.join(src, '$SYSPRO0.VR8')); assert z == 0
    sa, a = vr8(os.path.join(src, '$SYSPROA.VR8'))
    sb, bb = vr8(os.path.join(src, '$SYSPROB.VR8'))
    assert sa == sb == 0x20000 and full[0x20000:] == a
    for name, img in (('v3205a.bin', full), ('v3205b.bin', full[:0x20000] + bb)):
        open(os.path.join(out, name), 'wb').write(img)
        print(name, hex(len(img)), 'free up to 1 MB:', 0x100000 - len(img))

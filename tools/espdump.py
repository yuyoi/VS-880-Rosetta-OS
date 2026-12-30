"""List the VS-880's main-board ESP2 mixer programs (addresses are for the 3.205B image).
usage: python -I tools/espdump.py v3205b.bin <out folder>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esp
PROG = {'mixer_core0': (0xE5F0C, 0x2D7), 'mixer_core1': (0xE6A68, 0x25E), 'second_core0': (0xE7764, 0xA6), 'second_core1': (0xE79FC, 0xF2)}
if __name__ == '__main__':
    b = open(sys.argv[1], 'rb').read(); os.makedirs(sys.argv[2], exist_ok=True)
    for name, (at, n) in PROG.items():
        with open(os.path.join(sys.argv[2], name + '.asm'), 'w') as f:
            for i in range(n):
                w = b[at + 4 * i:at + 4 * i + 4]
                d = (esp.rom_to_dsp(int.from_bytes(w[:3], 'big')) | w[3] << 24) & 0xFFFFFFF
                f.write('%03x  %s  %s\n' % (i, w.hex(), esp.disasm_word(d, i, int(name[-1]))))
        print(name, n, 'words of 768')

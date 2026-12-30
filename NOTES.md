# VS-880 findings

Read from OS 3.205 (A and B) and 1.08. **Nothing here has been run on a real VS-880 yet.** Addresses are for 3.205B unless noted.

## Update files
| Set | Contents |
|---|---|
| Zip, 3.205 | `$SYSPROA` = 3.20A, `$SYSPROB` = 3.20B, `$SYSPROG` = a third build stamped 00:00:00, `$SYSPRO0` = boot block + 3.20A |
| MIDI, 3.205 | A and B as 8 Standard MIDI Files each, byte-identical to the Zip files |
| MIDI, 1.081 | 8 files; the version string inside says "1.080 Dec 16 1996" |

- `.VR8` = u32 load address, u32 end address, raw data.
- MIDI = `F0 41 00 7C 12 | 00 00 00 PP | 4 nibbles offset | 7-bit packed data | checksum F7`. All checksums pass.
- Not compressed, not encrypted.

## CPU and memory map
Hitachi SH-1, SH7034 class (reset vector 0x410, stack 0x0FFFFFFC, on-chip RAM from 0x0FFFF000).

| Address | What | Confidence |
|---|---|---|
| 0x000000-0x0FFFFF | flash, 1 MB: boot at 0x0 ("VS-880Bt Ver1.02"), effect patches at 0x10000 ("VS-880P1"), OS at 0x20000 ("VS-880VS") | high |
| 0x02180000 (8 bit) | SCSI controller, MB89352-style registers; data port 0x03000000 | likely |
| 0x02200000 (8 bit) | **ESP2, main board, the mixer**: core 0 +0x0000, core 1 +0x1000, 0x300 words x 4 bytes, mode latch 0x02202003, busy = bit 7 of 0x02200003 | high |
| 0x02380000 (8 bit) | gate array: panel, encoder (0x3C event type, 0x3D encoder, 0x3E data), LCD at 0x38/0x39 | mostly |
| 0x09000000 (16 bit) | DRAM, 2 MB | high |
| 0x0A100000 (16 bit) | IDE registers | likely |
| 0x0A280000 (16 bit) | **RSP2, the recording compressor**: address port +4, data port +6, set-up +0x10 to +0x1A | high |

VS-840EX for comparison: ESP2 at 0x800000 / 0x801000, latch 0x802003, busy 0x800003. Same layout, different base.

## Main ESP2 (mixer)
- Loader 0x67F26. Core 0 from 0xE5F0C (0x2D7 words), core 1 from 0xE6A68 (0x25E words). Second set: 0xE7764 (0xA6) and 0xE79FC (0xF2).
- 165 of core 0's 621 non-trivial words also occur in the VS-840EX boot program.
- Mute 0x6939E (64 callers), master level 0x68DE0.
- No external-memory slots are used by these programs. Whether a delay RAM is fitted is unknown.
- 41 and 162 program words are free. The time budget per sample hasn't been measured.

## RSP2 (recording compressor)
- Decodes as an SSP1601 / Z89C00 type core, the family used in Sega's Virtua Racing cartridge (SVP). All four programs decode with no overlapping instructions and no stray jumps. One instruction form (0x25xx) is still unknown.
- Loader 0x98AE8, four programs picked at 0x98F4C: sources 0xED54A, 0xEB7E6, 0xE9940, 0xEF33E.
- Program space: 0x0000-0x0D7F, 0x1D80-0x1FFB, vectors 0x2FFC-0x2FFF.
- It handles blocks of 8 samples for 8 tracks, picks tracks by bit mask and packs bits.

## VS8F-1 effects board
- A small computer of its own: SuperH code, its own ESP2, its own memory.
- Linked to the VS-880 by the CPU's serial port SCI1 (0x05FFFEC8-0x05FFFECD, async; rate register 9, then 1).
- At start-up 0x6539C uploads the board's program: 0x7480 bytes from 0x9AB08.
- Packets: 0x5D462 (r4 board address, r5 length, r6 data). Board addresses: ESP2 core 0 0x40000, core 1 0x40400, registers 0x42000.
- "Board present" = bit 0 of 0x0FFFF004. Check: 0x6518C / 0x64E04.
- Not known yet: connector pinout, voltages, audio format.

## Routing
Channel sends EFFECT 1 / EFFECT 2 (pre or post), BUSS, AUX-A / AUX-B. Both effects have send level and balance, return level, balance and destination, and an insert switch with its own send and return level.

## Boot and rescue
- 0xD58: checks the panel keys, then 0xF5E looks for "VS-880VS" at 0x20000 and at the end marker (address stored at 0x20008).
- Marker missing: "Illigal SYSTEM !", then the boot block's own MIDI updater (0x16A0). Marker fine: jump to 0x20440.
- No checksum over the OS was seen in that check.
- **Rule: never write below 0x20000.** Roland's MIDI set and `$SYSPRO0` include that area.

## Free flash after the OS
3.20A 22,020 bytes, 3.20B 4,032 bytes, 1.08 93,636 bytes.

## Test mode
Service menus around 0xE3FAD: LCD, LED, panel, analog, digital I/O, SCSI, IDE, MIDI, RSP2, VS8F-1. The keys that open them haven't been found yet.

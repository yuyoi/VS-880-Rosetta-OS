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

## New songs and MIDI settings
Asked for by lvk: new songs that start ready for SysEx control, for example with Maurice Hissink's VS880-Control-Room. Read from the code of 3.205; not tested on a real VS-880.

- Defaults for a new song: routine at 0x8E668 in 3.205B (0x8DBBC in A, 0x8E1A8 in G, same code). Call path in B: 0xB8590 -> 0x8E81C.
- What a new song gets: DeviceID 17, MIDIThr Out, SysEx.Rx **On**, SysEx.Tx Off, MMC on, CtrType Off, P.C.Eff Off.
- **Possible without new firmware:** with `SysPrmKeepSw` On (SYSTEM PRM menu) a new song takes another path (0x8E878) that skips these defaults, so the settings of the current song stay. The switch is in the settings block saved to flash.
- **As a patch:** SysEx.Tx On is one instruction (+0x32 from the routine: 2140 -> 2150). SysEx.Tx, CtrType = Excl and P.C.Eff On together are six. Tried on A, B and G by running the routine in a small simulator: only those settings change. No image has been built.
- **SysEx.Tx alone is the quiet choice.** Every place found that sends SysEx unasked also needs CtrType = Excl; the rest are answers to requests. With P.C.Eff On, Program Changes on channel 1 / 2 switch FX1 / FX2 (0x7E428, bank from CC 32, needs the VS8F-1), which can surprise people who run a sequencer.

SysEx access, in the code of 3.205B:

- Remote writes to DeviceID, MIDIThr, SysEx.Rx and SysEx.Tx (addresses 00 00 12 to 15) are thrown away (0x80492-0x804AE). These have to be set on the unit.
- Open to remote writes (for DeviceID 17):
  - CtrType = Excl: `F0 41 10 7C 12 00 00 1C 02 62 F7`
  - P.C.Eff = On: `F0 41 10 7C 12 00 06 54 01 25 F7`
- Areas the write handler takes (0x6B1A0, first address byte): 00 to 05, 08 to 12 (hex). Reads take the same ones without 05. 03 is the locators.
- **Careful with area 05:** it runs commands (24 of them, with busy and error answers). Command 02 looks like a track copy. They can change recordings, so don't try them on a disk that matters.

## Outboard return as Mid/Side
Idea by lvk: AUX left to a mono compressor, AUX right to a chorus or delay, and decode the pair as Mid + Side on the way back (L = M + S, R = M - S). Read from 3.205B and run in a small simulator; no image built, not tested on a real VS-880.

- **No new DSP code is needed on the stereo input.** Every mono source in the ESP2 mixer has its own number to the left bus and to the right bus, and the number can be negative (the OS packer 0x68A84 handles the sign).
- The VS-880 has no AUX return of its own. Outboard gear comes back on StereoIn (StIn Level, StIn Bal) or on input channels.
- StereoIn: routine 0x861A4, two mono slots (DSP words 0x01A and 0x027). Stock: L in = (l, 0), R in = (0, r). Mid/Side: L in = (l, l), R in = (r, -r).
- **As a patch, three instructions:** 0x861EE E500 -> 65E3, 0x861F6 65D3 -> 65DB, 0x861FC E400 -> 64D3. This is always on; a menu switch needs extra code.
- StIn Bal then sets mid against side, so it works as a width control.
- Mid + side is louder than either alone and can clip: turn StIn Level down.
- Stereo-linked input channels write their numbers the same way (0x83EA4, 0x83A94). Probably the same kind of change, not tried.
- Effect returns (0x85A66) only have left to left and right to right. Mid/Side there needs new DSP code.

## Loop between the punch points, and overdub
Asked for by lvk. Read from the code of 3.205B and Roland's manual (p. 65, 66, 146). Not simulated, not tested.

**Loop**
- **Possible by hand today:** hold LOOP and press two locators, then hold AUTO PUNCH and press the same two. For recording, the manual wants the loop wider than the punch area.
- LOOP: on/off 0x903DE04, start 0x9043BC4, end 0x9043BC8. AUTO PUNCH: on/off 0x903DE08, in 0x9043BCC, out 0x9043BD0.
- **Room for a shortcut:** pressing AUTO PUNCH while LOOP is held does nothing today (key table entry 0xCA29A = FF). A new key code there plus a small routine could copy the punch points to the loop.
- The jump back is stop, locate, start (0x8D91E, 0x8DEF4, 0x8D99C), and it waits for the disk. Expect a gap; its length isn't known.
- Record arm (0x903DE0C) is cleared after every pass (0x7B118, 0x7B140), so REC has to be pressed again each time round.

**Overdub**
- **Not possible on one track with Roland's disk code.** Each track has one stream and one 128 KB buffer (from 0x9051AB8), and it either plays or records. The start routine 0x99BC8 takes the recording tracks out of the play mask, and punch-in (0x8D40C) stops the armed tracks before it records them.
- **Possible in principle with two tracks:** A plays while A + the new sound is recorded on B, then they swap. By hand that is a normal track bounce. Swapping by itself at every loop end is a bigger firmware job.
- Four tracks can record at once, so four overdubs at most, with nothing else playing. It is still eight streams in total, so the disk load should be no higher than normal.

## Boot and rescue
- 0xD58: checks the panel keys, then 0xF5E looks for "VS-880VS" at 0x20000 and at the end marker (address stored at 0x20008).
- Marker missing: "Illigal SYSTEM !", then the boot block's own MIDI updater (0x16A0). Marker fine: jump to 0x20440.
- No checksum over the OS was seen in that check.
- **Rule: never write below 0x20000.** Roland's MIDI set and `$SYSPRO0` include that area.

## Free flash after the OS
3.20A 22,020 bytes, 3.20B 4,032 bytes, 1.08 93,636 bytes.

## Test mode
Service menus around 0xE3FAD: LCD, LED, panel, analog, digital I/O, SCSI, IDE, MIDI, RSP2, VS8F-1. The keys that open them haven't been found yet.

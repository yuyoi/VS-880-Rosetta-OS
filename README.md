<p align="center"><a href="https://yuyoi.github.io/"><img src="https://yuyoi.github.io/img/rosetta-os-banner.png" width="100%" alt="Rosetta OS, new firmware for old gear: pixel art of the Hex Girl in a dragon hoodie"></a></p>

<p align="center"><a href="https://discord.gg/R3CQkFdRtf"><img src="https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white" alt="Join the Discord"></a> <a href="https://www.facebook.com/profile.php?id=61598448387037"><img src="https://img.shields.io/badge/Facebook-follow%20Rosetta%20OS-0866FF?logo=facebook&logoColor=white" alt="Follow Rosetta OS on Facebook"></a></p>

# VS-880 Rosetta OS

> **Work in progress, day one (2026-12-30). There is nothing to flash yet.** This repo has the first map of the
> Roland **VS-880** from its own firmware, and the tools that made it. Everything was read from the code; nothing has
> been tested on a real VS-880. Questions, photos and hardware reports: **[Discord](https://discord.gg/R3CQkFdRtf)**.

Goal: custom firmware and custom effects for the Roland **VS-880** digital studio, in the Rosetta family next to the
[SP-808](https://github.com/yuyoi/Sp-808-rosetta-looper-OS-) and the
[VS-840EX](https://github.com/yuyoi/vs-840ex-sampler-conversion-Rosetta-OS).

## What we found

- **Every VS-880 has a Roland ESP2 DSP on the main board, running the mixer.** Same chip family and same way of
  loading programs as the SP-808 and VS-840EX, so the ESP2 tools carry over.
- **The CPU is a Hitachi SH-1**, not the H8S of the other two. Menus and control code have to be written new.
- **The "RSP2" chip is the recording compressor.** Its code decodes as an SSP1601-type DSP core, the family used in
  Sega's Virtua Racing cartridge.
- **The VS8F-1 effects board is a computer of its own** (CPU, ESP2, memory). The VS-880 uploads its program and
  controls it over a **serial line**.
- **The boot block has its own MIDI updater**, used when the OS is missing. A good sign for recovery, untested.
- **New songs can probably keep your MIDI / SysEx settings with a switch Roland already built in** (`SysPrmKeepSw`),
  untested. Details in [NOTES.md](NOTES.md#new-songs-and-midi-settings).
- **An outboard return can be decoded as Mid/Side** on the stereo input with three changed instructions. Works in a
  simulator, untested on hardware. [Details](NOTES.md#outboard-return-as-midside).
- **Looping between the punch points already works by hand; overdub on one track doesn't fit Roland's disk code.**
  [Details](NOTES.md#loop-between-the-punch-points-and-overdub).

## The plan

- **Custom effects without a VS8F-1.** *Idea and hardware design: yuyoi.*
  1. Small effects inside the main ESP2: there is some free program space.
  2. Our own ESP DSP board on the VS8F-1 header. Control is serial, which suits an ESP32-type board.
- After that, Rosetta menus on the VS-880 itself.

## State in one look

| part | state |
|---|---|
| decode Roland's MIDI and Zip updates, all checksums | works, both give the same bytes |
| SH-1 disassembly of 3.205 A/B and 1.08 | works |
| main ESP2 mixer programs | decoded, not yet understood word by word |
| RSP2 programs | decoded, one instruction form unknown |
| VS8F-1 header: pinout, voltage, audio format | **needed**, service manual or measurements |
| free time per sample in the ESP2 | not measured |
| test on a real VS-880 | not done |
| a build to flash | not yet |

## Use the tools

Bring Roland's **own update files** for the VS-880. They are Roland's copyrighted code and are not in this repo.
Python 3, plus `pip install capstone` (version 5 or newer) for the SH-1 disassembler.

```
python -I tools/images.py <folder with the .VR8 files> work          # Zip update  -> v3205a.bin, v3205b.bin
python -I tools/decode_upd.py <folder> VS880B work/b.bin             # MIDI update -> the same image
python -I tools/shdis.py work/v3205b.bin work/b.asm work/b.pkl       # SH-1 listing with strings and pointers
python -I tools/espdump.py work/v3205b.bin work/esp                  # main ESP2 mixer programs
python -I tools/rsp2dis.py work/v3205b.bin 0 work/rsp2_0.asm         # RSP2 program 0 (0 to 3)
```

All addresses and findings are in **[NOTES.md](NOTES.md)**.

## How you can help

- Sharp photos of the VS-880 main board: the big Roland chips and the RAM next to them.
- The VS-880 or VS8F-1 service manual pages for the expansion connector.
- A VS-880 owner who wants to test, once there is something safe to test.

## Credits and legal

- **Made by JunkSmithWizard (JSW) together with Claude (Anthropic's AI).** Free, not for sale.
- Roland and V-Studio are trademarks of Roland Corporation. This project is not affiliated with Roland.
  No Roland code or data is distributed here. Please don't share built images: share this repo instead.
- MIT licensed (see `LICENSE`).

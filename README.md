# Yamaha DM3 Protocol Documentation

Reverse-engineered protocol documentation, tools, and automation scripts for the Yamaha DM3 digital mixer. Tested on firmware V3.10.

---

## Quick start

```bash
# Check Stereo bus fader position
echo 'get MIXER:Current/St/Fader/Level 0 0' | nc 192.168.x.x 49280

# Run the fader follower (mirrors Stereo fader → Mix 1 for sub control)
python3 dm3-fader-follow.py
```

---

## Repository contents

```
dm3-fader-follow.py                  Fader follower daemon (Stereo → Mix 1)
com.local.dm3-fader-follow.plist     macOS LaunchAgent for auto-start
tools/
  extract-firmware.py                Unpack MBDFArchive firmware to filesystem
docs/
  rcp-protocol.md                    Full RCP reference (port 49280)
  mmix-mprc-protocol.md              Binary protocol deep-dive (port 50368)
  signal-chain.md                    DSP signal chain, routing limits, sub workaround
  firmware-structure.md              MBDF format, filesystem layout, OS details
```

---

## Protocols

### RCP — port 49280

Line-delimited ASCII, no authentication. The DM3 pushes parameter change notifications unsolicited.

```
get MIXER:Current/St/Fader/Level 0 0
→ OK get MIXER:Current/St/Fader/Level 0 0 -4720

set MIXER:Current/Mix/Fader/Level 0 0 -3000

← NOTIFY set MIXER:Current/St/Fader/Level 0 0 500
```

Fader values are **dB × 100** (e.g. `-4720` = −47.20 dB, range −∞ to +10.00 dB).

**→ [Full RCP reference](docs/rcp-protocol.md)**

### MMIX/MPRC — port 50368

Binary TLV protocol used by DM3 Editor. Carries the full parameter model including output patch routing. Requires a 9-phase session handshake before accepting commands.

Use RCP for fader/mute control. Use MMIX/MPRC only if you need output routing changes.

**→ [Binary protocol reference](docs/mmix-mprc-protocol.md)**

---

## Fader follower

`dm3-fader-follow.py` mirrors the Stereo bus fader to Mix 1 in real-time. Useful when routing a subwoofer via Mix 1 and wanting the main fader to control overall level.

**Configuration** (top of script):

```python
DM3_IP      = '192.168.x.x'   # DM3 IP address
TRIM_OFFSET = 0                # dB×100 offset, e.g. -300 = sub runs 3dB lower
```

**Run as a background service on macOS:**

```bash
# Edit the plist to match your paths first
cp com.local.dm3-fader-follow.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.local.dm3-fader-follow.plist
```

---

## Signal chain & routing limitations

The DM3's internal DSP chain places the ToMatrix send point **before** the main fader:

```
Input → PEQ → GEQ → Compressor → Delay → [ToMatrix] → Fader → Output
```

This means you cannot route a post-fader signal to an Omni output via Matrix. DCA groups also only support input channels — bus outputs cannot be DCA-assigned. These are confirmed firmware constraints, not configuration issues.

**→ [Signal chain detail and workarounds](docs/signal-chain.md)**

---

## Firmware extraction

```bash
python3 tools/extract-firmware.py DM3_firmware_V3.10.bin ./output
```

Unpacks the `#YAMAHA MBDFArchive` container (zlib → gzip → tar) to a directory. The extracted filesystem includes the full MMS XML parameter model in `Descriptor/`, which was used to produce the documentation in this repo.

The firmware binary is Yamaha's copyrighted property — this tool is for device owners to inspect their own firmware.

**→ [Firmware structure documentation](docs/firmware-structure.md)**

---

## Related projects

- [bitfocus/companion-module-yamaha-rcp](https://github.com/bitfocus/companion-module-yamaha-rcp) — Bitfocus Companion module using RCP
- [BrenekH/yamaha-rcp-docs](https://github.com/BrenekH/yamaha-rcp-docs) — RCP documentation (TF-series focused)
- [arachsys/montage](https://github.com/arachsys/montage) — Firmware analysis for Yamaha Montage synthesiser (same ARM32 Linux platform)

---

## Disclaimer

This documentation was produced by reverse engineering for interoperability purposes. The firmware binary is Yamaha's copyrighted property and is not included or redistributed here. Use at your own risk.

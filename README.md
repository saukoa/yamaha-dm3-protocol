# Yamaha DM3 Protocol Documentation

Reverse-engineered protocol documentation and automation tools for the Yamaha DM3 digital mixer. Tested on firmware V3.10.

## RCP — Remote Control Protocol (port 49280)

The DM3 exposes an official Yamaha text-based Remote Control Protocol on TCP port 49280. It is line-delimited ASCII with no authentication required. This is the same RCP used across the Yamaha ProAudio range (TF, CL, QL series) but was not previously documented for the DM3.

### Protocol basics

```
# Get a parameter value
get MIXER:Current/St/Fader/Level 0 0
→ OK get MIXER:Current/St/Fader/Level 0 0 -4720

# Set a parameter value
set MIXER:Current/Mix/Fader/Level 0 0 -3000
→ (no response on success)

# The mixer pushes changes unsolicited — no subscription needed
← NOTIFY set MIXER:Current/St/Fader/Level 0 0 500
```

Fader values are in units of **dB × 100** (e.g. `-4720` = −47.20 dB). Range is `-32768` (−∞) to `1000` (+10.00 dB).

### Confirmed addresses

| Address | Description |
|---|---|
| `MIXER:Current/St/Fader/Level 0 0` | Stereo bus fader level |
| `MIXER:Current/St/Fader/On 0 0` | Stereo bus on/off (0/1) |
| `MIXER:Current/Mix/Fader/Level 0 0` | Mix 1 fader level |
| `MIXER:Current/Mix/Fader/Level 1 0` | Mix 2 fader level |
| `MIXER:Current/Mix/Fader/Level 2 0` | Mix 3 fader level (etc. up to Mix 6) |
| `MIXER:Current/Mix/Fader/On 0 0` | Mix 1 on/off |
| `MIXER:Current/DCA/Fader/Level 0 0` | ❌ Returns `ERROR UnknownAddress` — DCA not exposed via RCP |

### Quick test

```bash
# Check Stereo fader position
echo 'get MIXER:Current/St/Fader/Level 0 0' | nc 192.168.x.x 49280
```

---

## Fader Follower

`dm3-fader-follow.py` mirrors the Stereo bus fader to Mix 1 in real-time. Useful when routing a subwoofer via Mix 1 and wanting the main fader to control overall level.

Connects to port 49280, listens for `NOTIFY` pushes, and mirrors any Stereo fader movement to Mix 1. No polling — reacts only on change. Reconnects automatically if the DM3 reboots.

**Configuration** (top of script):

```python
DM3_IP      = '192.168.x.x'   # DM3 IP address
TRIM_OFFSET = 0                # dB×100 offset, e.g. -300 = sub runs 3dB lower
```

**Run manually:**

```bash
python3 dm3-fader-follow.py
```

**Run as a background service on macOS** (auto-starts on login):

```bash
# Edit the plist to match your paths first
cp com.local.dm3-fader-follow.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.local.dm3-fader-follow.plist
```

---

## MMIX / MPRC Binary Protocol (port 50368)

The DM3 also exposes a binary protocol on TCP port 50368. This is the protocol used by DM3 Editor and carries the full parameter model — mixing, routing, processing, scene recall, everything.

### Session establishment

Connection requires a 9-phase handshake before the mixer accepts SET commands:

1. Send MPRO auth request
2. Receive MPRO auth response
3. Send EEVT keepalive setup
4. Send MMIX service connect
5. Receive MMIX service sync (~186 KB of full mixer state)
6. Send MMIX ACK
7. Send service ACKs for: MPRC, MFX, MSUP, MVOL, MSTS, MSCL, MSCS, MCST
8. Mixer is now ready to accept SET commands

### MMIX SET packet format

Big-endian TLV. A parameter SET is 106 bytes:

```
4d4d4958  MMIX magic
00000062  body length (98)
...
[address: 3× uint32 big-endian]   collection, subcollection, parameter
[value: uint32 or int16]
```

### Known MMIX parameter addresses

| Address `[a, b, c]` | Parameter | Type |
|---|---|---|
| `[6, 7, 0]` | Stereo bus fader level | int16 (dB×100) |
| `[6, 7, 1]` | Stereo bus on/off | uint32 |
| `[4, 7, 1]` | Matrix bus on/off | uint32 |
| `[6, 6, 0]` | Stereo → Matrix send level | int16 |
| `[6, 6, 2]` | Stereo → Matrix send on/off | uint32 |
| `[6, 6, 3]` | Stereo → Matrix send Pre/Post | uint32 (0=Post, 1=Pre) |

### MPRC output patch routing

Output ports (Omni 1–4, etc.) are routed via MPRC SET commands. The `Source` uint32 value identifies the signal tap:

| Source value | Signal |
|---|---|
| `0x04200000`–`0x04200005` | Mix 1–6 bus output |
| `0x04600000` / `0x04600001` | Stereo bus output L / R |
| `0x14400000` / `0x14400001` | Matrix bus output L / R |

---

## Firmware Structure

The DM3 firmware `.bin` file uses the `#YAMAHA MBDFArchive` container format:

```
Offset 0x00:  "#YAMAHA MBDFArchive\0"  — magic (20 bytes)
Offset 0x20:  "DM3\0"                  — product ID
Offset 0x34:  "V3.10\0"                — version string
Offset 0x38:  16 bytes                 — checksum (algorithm unknown)
Offset 0x48:  "#FIRMWARE\0"            — block marker
Offset 0xac:  zlib stream              — compressed payload
```

The compressed payload decompresses (zlib → gzip → tar) to the application filesystem:

```
app_console           Main application binary (ARM32 ELF, ~16MB, Qt)
SystemSetting.ini     Runtime configuration
Descriptor/           MMS XML parameter model files (mms_Mixing.xml, etc.)
FactoryPreset/        Factory scene and preset files
Font/                 UI fonts
Image_rcc/            Qt resource files
*.sh                  Utility shell scripts
```

**Notable findings:**
- Firmware V3.10 is **not asymmetrically signed** (unlike DM5 V2.01 which is encrypted)
- The DM3 runs Linux ARM32 as root with systemd
- SSH (port 22) is not enabled
- Application installs to `/yamaha/app/`, user data at `/yamaha/userdata/`
- USB drives mount at `/run/media/sda1`

---

## Signal Chain

Understanding the Stereo bus processing order is important for routing decisions:

```
Input → PEQ → GEQ → Compressor → Delay → [ToMatrix send] → Fader → Output
```

The ToMatrix send point is **before** the fader. This means:

- Any signal sent to Matrix (and therefore to any Mix-routed output) is **pre-fader**
- Moving the main Stereo fader does not affect Matrix/Mix send levels
- There is no post-fader, pre-EQ tap exposed in the output patch bay
- DCA groups only support input channels — bus outputs cannot be DCA-assigned

The `METERCAT_STEREO_PRE_EQ` and `METERCAT_STEREO_PRE_FADER` tap points exist internally (confirmed in firmware strings) but are exposed for **metering only**, not for output routing.

---

## Related projects

- [bitfocus/companion-module-yamaha-rcp](https://github.com/bitfocus/companion-module-yamaha-rcp) — Bitfocus Companion module using RCP
- [arachsys/montage](https://github.com/arachsys/montage) — Similar firmware analysis for Yamaha Montage synthesiser (same ARM32 Linux platform)
- [BrenekH/yamaha-rcp-docs](https://github.com/BrenekH/yamaha-rcp-docs) — RCP documentation (TF-focused)

---

## Disclaimer

This documentation was produced by reverse engineering for interoperability purposes. The firmware binary is Yamaha's copyrighted property and is not included or redistributed here. Use at your own risk.

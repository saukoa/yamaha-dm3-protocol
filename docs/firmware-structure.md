# DM3 Firmware Structure

The DM3 firmware uses a container format called `#YAMAHA MBDFArchive`. This document describes the format, how to extract it, and what's inside.

The firmware binary is Yamaha's copyrighted property. This document describes the format for interoperability and research purposes only. Use `tools/extract-firmware.py` to inspect firmware you already own — do not redistribute firmware files.

---

## MBDFArchive container format

```
Offset  Size  Content
0x00     20   Magic: "#YAMAHA MBDFArchive\0"
0x24      4   Product ID null-terminated string (e.g. "DM3\0")
0x35      1   Version major (e.g. 0x03 = version 3)
0x36      1   Version minor (e.g. 0x0a = .10)
0x38     16   Checksum field (algorithm unknown — see below)
0x48      9   Block marker: "#FIRMWARE\0"
0xac     ...  zlib-compressed payload
```

### Decompression chain

```
fw[0xac:]  →  zlib.decompress()  →  gzip  →  tar  →  filesystem
```

The outer zlib stream decompresses to a gzip file, which in turn decompresses to a tar archive containing the full application filesystem.

### Extraction

```bash
python3 tools/extract-firmware.py DM3_firmware_V3.10.bin ./output
```

Output (truncated):

```
Product:  DM3
Version:  V3.10
Checksum: a68364ab21c74cb68eeda17472d57581  (algorithm unknown)

Extracting 345 files to ./output/
   181,151  Descriptor/mms_Mixing.xml
    40,561  Descriptor/mms_ConsoleStatus.xml
    34,743  Descriptor/mms_Setup.xml
    29,188  Descriptor/mms_Volatile.xml
    16,580,064  app_console
...
```

---

## Filesystem layout

The tar archive extracts to a flat directory (no leading path prefix) with this structure:

```
app_console              Main application binary (ARM32 ELF, ~16 MB, Qt framework)
SystemSetting.ini        Runtime configuration (paths, ports, timeouts)
Iqcparam.ini             IQ calibration parameters
Descriptor/              MMS XML parameter model files
  mms_Mixing.xml         Full mixing parameter model (collections, types, ranges)
  mms_Processing.xml     Output patch routing model
  mms_Setup.xml          System setup parameters
  mms_ConsoleSetup.xml   Console UI configuration
  mms_ConsoleStatus.xml  Console status parameters
  mms_FX.xml             FX parameters
  mms_Meter.xml          Meter configuration
  mms_Security.xml       Security/lock settings
  mms_Fading.xml         Scene fading parameters
  mms_SceneInfo.xml      Scene metadata
  mms_SceneList.xml      Scene list
  mms_SceneStatus.xml    Scene status
  mms_Backup.xml         Backup parameters
  mms_Calibration.xml    Calibration data
  mms_Diagnostics.xml    Diagnostic parameters
  mms_ProjectInfo.xml    Project metadata
  mms_PresetInfo.xml     Preset metadata
  mms_Property.xml       Device property parameters
  mms_StaticSetup.xml    Static setup parameters
  mms_Status.xml         Status parameters
  mms_Volatile.xml       Volatile/runtime parameters
FactoryPreset/           Factory scene and channel preset files (.dm3p)
Font/                    UI font files
Image_rcc/               Qt resource files (icons, graphics)
generate_log.sh          Log generation utility
diskinfo.sh              Disk info utility
getLabel.sh              Label extraction utility
format.sh                Storage format utility (references systemctl, USB paths)
```

---

## Runtime environment

The DM3 runs Linux ARM32 as root with systemd. Key paths at runtime (from `SystemSetting.ini`):

| Path | Contents |
|---|---|
| `/yamaha/app/` | Application binaries and Descriptor/ files |
| `/yamaha/userdata/` | User scenes, presets, settings |
| `/yamaha/firmware/` | Firmware update staging |
| `/run/media/sda1` | USB drive mount point |

```ini
# SystemSetting.ini (selected entries)
ApplicationPath=/yamaha/app
UserDataPath=/yamaha/userdata
FirmwarePath=/yamaha/firmware
```

The `format.sh` script confirms systemd: `systemctl stop yamaha-recplay` / `systemctl start yamaha-recplay`. SSH (port 22) is not enabled.

**Open TCP ports (full scan of 1–65535 on V3.10):**

| Port | Service | Notes |
|---|---|---|
| 5355 | LLMNR | Link-Local Multicast Name Resolution — passive, no TCP response |
| 49280 | RCP | Text protocol — mixing control |
| 49312 | SCP / R2D | Device telemetry — `R2D:` namespace, 59 read-only parameters |
| 50001 | Diagnostics | `DiagFramework::DiagConsole` — line-delimited command shell |
| 50368 | MMIX/MPRC | Binary protocol — DM3 Editor |

**Port 49312** runs Yamaha's SCP (Simple Control Protocol) exposing the R2D (Remote 2 Device) namespace. It is a device health and telemetry protocol — not for audio control. All 59 parameters are read-only. Example: `get R2D:Profile/Version/Firmware 0 0` → `"V3.10a"`. See the wiki Additional Ports page for the full parameter table with live values.

**Port 50001** is a diagnostics shell. Working commands: `DANTE_VER_FIRM`, `DANTE_VER_HARD`, `DANTE_VER_YAMAHA`, `ECHO ON/OFF`, `DEBUG_START`, `DEBUG_END`. **`DIAG_INIT` halts the entire application and requires a power cycle — do not send it remotely.** Hardware commands (`FPGA_MUTE`, `ALL_LEDS`, `DA_AMUTE`, `DBG_CALIB`, `ADDA_ENABLE/DISABLE`) exist in the firmware binary but must not be run on a live system.

---

## Checksum field

16 bytes at offset `0x38`. The algorithm is unknown.

Attempts that did not match (tested against full file, zlib payload, uncompressed tar, various header offsets):
- MD5
- SHA-256 (first 16 bytes)
- CRC32 (zero-padded)
- Adler-32 (zero-padded)
- HMAC-MD5 with keys: `yamaha`, `DM3`, `FLIP`

The checksum is likely verified by the bootloader only, not by `app_console`. The main application does not appear to validate this field at runtime.

---

## V3.10 vs DM5 V2.01

| | DM3 V3.10 | DM5 V2.01 |
|---|---|---|
| Container format | MBDFArchive | MBDFArchive |
| Signing | Not asymmetrically signed | Encrypted |
| Extractable | Yes (zlib → gzip → tar) | No (encryption layer present) |

DM5 V2.01 uses an encrypted payload. The extraction method described here does not apply to it.

---

## Precedent: Yamaha Montage

The Yamaha Montage synthesiser uses the same ARM32 Linux platform. The [arachsys/montage](https://github.com/arachsys/montage) project documents a method to obtain a shell via the firmware update path (USB boot with a custom ext2 image). The DM3 uses a different update mechanism (the `.bin` file is applied from USB or over the network) and SSH is not available, so this approach does not directly transfer — but the platform similarities are relevant context.

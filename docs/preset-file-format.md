# Preset File Format

Channel presets are stored as `.dm3p` files in `FactoryPreset/Library/BankA/` within the firmware, and in user storage at `/yamaha/userdata/`. Filenames are UUIDs with no human-readable component (name and metadata are stored inside the file).

---

## Container

`.dm3p` files use the `#YAMAHA MBDFPreset` container — same 72-byte header structure as the firmware MBDFArchive.

```
Offset  Size  Content
0x00     20   Magic: "#YAMAHA MBDFPreset\0\0"
0x1b      1   0x24 (offset to product ID field)
0x24      4   Product ID: "DM3\0"
0x38     16   File UUID (unique per file — not a checksum)
0x48     12   "#MMS FIELD\0\0"
0x54     16   Content type: "Preset\0\0\0\0\0\0\0\0\0\0"
0x64      4   MMSXLIT block size (LE uint32)
0x68      8   "MMSXLIT\0"
0x70     16   XLIT type: "PresetInfo\0\0\0\0\0\0"
0x90     32   Schema UUID (ASCII hex, same across all same-type files)
0xb8+    ...  COL0 collection blocks
```

The 16-byte UUID at 0x38 is unique to each file and identifies the specific preset instance.

---

## COL0 collection block format

After the header, all data is stored as a sequence of `COL0` (Collection 0) blocks:

```
Offset  Size  Content
+0x00     4   Block total size (LE uint32)
+0x04     4   Data payload size (LE uint32)
+0x08    16   Block name (null-padded, e.g. "COL0PresetInfo")
+0x18    16   Unknown (zero-padded)
+0x28     4   Data offset (LE uint32)
+0x2c     4   Unknown
+0x30     4   Data payload size (repeated)
+0x34     4   Block count or type
+0x38+   ...  Data payload
```

---

## Preset metadata fields (from MMSXLIT schema, all dm3p files)

| Field | Description |
|---|---|
| `ProductName` | Always `"DM3"` |
| `ProductSubName` | Variant (e.g. `"DM3S"`) |
| `IncludedChNum` | Number of channels in preset |
| `ChType` | Channel type (input, ST in, FX return, mix, matrix, stereo) |
| `Protect` | Protect flag |
| `Title` | Preset name (user-visible) |

---

## File sizes and content types

Three distinct sizes exist in the factory library — differences reflect which parameter blocks are included:

| Size (bytes) | Content |
|---|---|
| 2,988 | Minimal — metadata + basic channel parameters only |
| 5,808 | Partial channel strip |
| 7,472 | Standard — full channel strip (EQ, comp, gate, delay, sends) |
| 9,424 | Extended — with additional processing blocks |
| 10,120 | Full — all blocks including FX routing |

---

## Schema UUID

The 32-character hex string at offset 0x90 is the same across all standard `.dm3p` files:

```
5fd99703ed425f9cfcfeaa857e6c265b
```

The Dante preset (in `FactoryPreset/Library/Dante/`) has a different UUID, confirming it uses a different schema.

---

## Related

- docs/scene-file-format.md — same MBDF container family, full mixer scope
- docs/mmix-mprc-protocol.md — `mms_PresetInfo.xml` defines the schema
- docs/firmware-structure.md — `tools/extract-firmware.py` extracts the factory preset files

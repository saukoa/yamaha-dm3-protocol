# Scene File Format

DM3 scenes (full mixer state snapshots) are stored as `.dm3s` files. Factory scenes live in `FactoryPreset/SceneList/BankA/` and `BankB/` within the firmware. User scenes are stored in `/yamaha/userdata/`.

---

## File types

Three related file types exist in the MBDF container family:

| Extension | Magic | Size | Description |
|---|---|---|---|
| `.dm3s` | `#YAMAHA MBDFScene` | 45,120 bytes (fixed) | Single scene — full mixer state |
| `.dm3p` | `#YAMAHA MBDFPreset` | 2,988–10,120 bytes | Channel strip preset |
| `.bup` | `#YAMAHA MBDFBackup` | varies | Scene list / backup index |

---

## Container header (all types — 72 bytes)

```
Offset  Size  Content
0x00     20   Magic: "#YAMAHA MBDFScene\0\0\0"
0x1b      1   0x24 (offset to product ID)
0x24      4   Product ID: "DM3\0"
0x38     16   File UUID (unique per file)
0x48     12   "#MMS FIELD\0\0"
0x54     16   Content type: "Scene\0\0\0\0\0\0\0\0\0\0\0"
0x64      4   MMSXLIT block size (LE uint32)
0x68      8   "MMSXLIT\0"
0x70     16   XLIT type: "SceneInfo\0\0\0\0\0\0\0"
0x90     32   Schema UUID (same across all dm3s files)
0xb8+    ...  COL0 collection blocks
```

Same structure as docs/preset-file-format.md — only the magic string and content type name differ.

---

## Scene metadata fields (from MMSXLIT schema)

| Field | Description |
|---|---|
| `ProductName` | `"DM3"` |
| `ProductSubName` | Variant |
| `DataType` | Scene type |
| `Protect` | Protect flag |
| `Title` | Scene name (user-visible) |
| `Comment` | User comment |
| `OwnerName` | Author name |

---

## Scene vs preset scope

| | Preset (`.dm3p`) | Scene (`.dm3s`) |
|---|---|---|
| Scope | Single channel strip | Full mixer state |
| File size | 2,988–10,120 bytes | 45,120 bytes (always fixed) |
| Routing | Not included | Included |
| Bus config | Not included | Included |
| Count in firmware | 283 | 15 |

The fixed 45,120-byte size for all scene files confirms scenes always store the complete parameter state regardless of what has been configured.

---

## Backup file (`.bup`)

`CurrentListBackupFile.bup` is an index file that:
- Uses the `#YAMAHA MBDFBackup` magic
- Contains a `SceneList` collection with references to `.dm3s` filenames
- Acts as the scene bank manifest — the mixer reads this to know which scenes are in which bank positions

```
COL0SceneList → COL0Bank → FileName entries (UUID.dm3s references)
```

---

## Schema UUID

All `.dm3s` scene files share the same schema UUID at offset 0x90:

```
797eb42b23fccdc3586d522c285b7ee6
```

Different from the preset schema UUID (`5fd99703...`), confirming separate schemas.

---

## Runtime scene count

`get R2D:DevStatus/SceneNo 0 0` on port 49312 returns the current scene name (e.g. `"B01"`). Scene recall via network requires the MMIX binary protocol (MSCS service on port 50368) — not available via RCP or SCP.

---

## Related

- docs/preset-file-format.md — same MBDF container, channel-strip scope
- docs/mmix-mprc-protocol.md — required for scene recall over the network
- docs/mmix-mprc-protocol.md — `mms_SceneInfo.xml`, `mms_SceneList.xml`, `mms_SceneStatus.xml`
- docs/firmware-structure.md — `tools/extract-firmware.py` extracts factory scenes

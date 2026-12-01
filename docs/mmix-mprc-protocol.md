# MMIX / MPRC Binary Protocol

The DM3 also exposes a **binary** protocol on **TCP port 50368**. This is the protocol used by DM3 Editor and carries the full parameter model — mixing, routing, processing, scene recall, everything. It is significantly more complex than RCP.

**For most automation tasks (fader control, muting, scene recall) use [RCP on port 49280](rcp-protocol.md) instead.** MMIX/MPRC is only necessary for output patch routing changes or bulk parameter reads.

---

## Overview

The protocol uses named service modules. The key ones:

| Module | Purpose |
|---|---|
| `MMIX` | Mixing parameters (faders, sends, EQ, comp, etc.) |
| `MPRC` | Processing / output patch routing |
| `MFX` | FX parameters |
| `MVOL` | Volume/meter data |
| `MSTS` | Status |
| `MSUP` | Supplementary |
| `MSCS` | Scene/snapshot |
| `MCST` | Custom fader layer |
| `MSCL` | Scene list |
| `MPRO` | Auth / session management |
| `EEVT` | Keepalive events |

---

## Session establishment

The DM3 ignores SET commands until a full handshake is completed. Order matters.

1. **Connect** TCP to port 50368
2. **Send MPRO auth request** (40-byte packet, magic `4d50524f`)
3. **Receive MPRO auth response** — mixer sends session ID and capabilities
4. **Send EEVT keepalive setup** — registers for event push notifications
5. **Send MMIX service connect** — requests MMIX service sync
6. **Receive MMIX sync** — mixer sends ~186 KB of full mixer state (all parameters)
7. **Send MMIX ACK** — acknowledge the sync
8. **Send service ACKs** for each of: `MPRC`, `MFX`, `MSUP`, `MVOL`, `MSTS`, `MSCL`, `MSCS`, `MCST`
9. Mixer is now ready to accept SET commands

---

## Packet format

All multi-byte integers are **big-endian**.

```
Offset  Size  Field
  0       4   Magic (ASCII service name, e.g. "MMIX" = 4d4d4958)
  4       4   Body length (uint32, bytes following this header)
  8+      N   Body (TLV content, service-specific)
```

### MMIX SET packet (106 bytes total)

A parameter SET is 106 bytes. The body encodes the target address as three uint32 values and the new value.

```
[0x00–0x03]  4d4d4958   "MMIX"
[0x04–0x07]  00000062   Body length = 98
[0x08–0x0b]  ...        Packet subtype / sequence
[...]        ...        Session ID and flags
[addr_a]     uint32     Collection index
[addr_b]     uint32     Sub-collection index
[addr_c]     uint32     Parameter index
[value]      int16/uint32  New value
```

The exact body layout was derived from pcap analysis of DM3 Editor traffic. The address triple `[a, b, c]` maps directly to the XML structure in `Descriptor/mms_Mixing.xml` within the firmware.

---

## Known MMIX parameter addresses

Confirmed by traffic capture on DM3 V3.10. The triple `[collection, subcollection, parameter]` indexes into the `mms_Mixing.xml` parameter model.

| Address `[a, b, c]` | Parameter | Type | Notes |
|---|---|---|---|
| `[6, 7, 0]` | Stereo bus fader level | int16 | dB×100, range −∞ to +10.00 |
| `[6, 7, 1]` | Stereo bus on/off | uint32 | 0=off, 1=on |
| `[4, 7, 1]` | Matrix bus on/off | uint32 | |
| `[6, 6, 0]` | Stereo → Matrix 1 send level | int16 | |
| `[6, 6, 2]` | Stereo → Matrix 1 send on/off | uint32 | |
| `[6, 6, 3]` | Stereo → Matrix 1 send Pre/Post | uint32 | 0=Post, 1=Pre |

---

## MPRC output patch routing

Output port routing is controlled via MPRC SET commands. Each output port has a `Source` uint32 that identifies which signal tap to route to that output.

### Output port counts (from `mms_Processing.xml`)

| Output | Ports |
|---|---|
| Omni (physical outputs 1–8, i.e. 4 stereo pairs) | 8 |
| USB to host | 18 |
| Dante | 16 |

### Known Source values

| Source uint32 | Signal |
|---|---|
| `0x04200000` | Mix 1 bus output |
| `0x04200001` | Mix 2 bus output |
| `0x04200002` | Mix 3 bus output |
| `0x04200003` | Mix 4 bus output |
| `0x04200004` | Mix 5 bus output |
| `0x04200005` | Mix 6 bus output |
| `0x04600000` | Stereo bus output L |
| `0x04600001` | Stereo bus output R |
| `0x14400000` | Matrix 1 bus output L |
| `0x14400001` | Matrix 1 bus output R |
| `0xFFFFFFFF` | Unassigned / none |

The upper nibble of the source value encodes the signal class; the lower bytes encode the index. The full enumeration of source values can be derived from the `mms_Processing.xml` and `mms_Mixing.xml` files in the extracted firmware.

---

## Why use RCP instead

| | RCP (port 49280) | MMIX/MPRC (port 50368) |
|---|---|---|
| Protocol | Line-delimited ASCII | Binary TLV |
| Auth | None | Session handshake (9 phases) |
| Use case | Fader control, mute, monitor | Full parameter model, patch routing |
| Complexity | Low | High |
| Tooling | `nc`, any TCP client | Requires protocol implementation |
| NOTIFY push | Yes (automatic) | Yes (after session setup) |

For anything that RCP exposes — fader levels, on/off, sends — use RCP. MMIX/MPRC is worth implementing only if you need output patch routing changes or parameters not in the RCP address space.

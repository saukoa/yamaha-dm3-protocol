# RCP — Remote Control Protocol

Yamaha DM3 exposes a text-based Remote Control Protocol on **TCP port 49280**. No authentication is required. This is the same RCP used across the Yamaha ProAudio range (TF, CL, QL series) but was not officially documented for the DM3 by Yamaha.

**All addresses in this document are live-tested on DM3 V3.10.** Addresses marked with ✓ return valid responses. The RCP exposes a subset of parameters only — faders, on/off, and ToMix send levels. Most DSP parameters (EQ, compressor, delay, gate), Matrix bus faders, and scene recall are not available via RCP.

---

## Connection

```bash
# Quick test — check Stereo bus fader position
echo 'get MIXER:Current/St/Fader/Level 0 0' | nc 192.168.x.x 49280
```

The connection is line-delimited ASCII over TCP. The DM3 pushes parameter change notifications unsolicited — no subscription or polling needed. Keep the connection open and read lines as they arrive.

---

## Message format

### Get

```
get <address> <index1> <index2>
→ OK get <address> <index1> <index2> <value>
```

### Set

```
set <address> <index1> <index2> <value>
→ (silent on success)
```

### Notify (unsolicited push)

```
← NOTIFY set <address> <index1> <index2> <value>
```

The DM3 sends a NOTIFY for every parameter change — from hardware moves, scene recalls, or other connected clients.

### Error response

```
← ERROR UnknownAddress
```

---

## Value encoding

- **Fader levels**: dB × 100, signed integer. Range `-32768` (−∞ / fully off) to `1000` (+10.00 dB). Unity (0 dB) = `0`.
- **On/Off**: `0` = off, `1` = on.

---

## Index encoding

For channel parameters: `index1` = channel number (0-based), `index2` = sub-index.
For ToMix sends: `index1` = channel, `index2` = mix bus number (0–5 for Mix 1–6).
For bus parameters: `index1` = bus number, `index2` = `0`.

---

## Confirmed address reference

### Input channels — 16 mono (index1 = 0–15) ✓

| Address | Description |
|---|---|
| `MIXER:Current/InCh/Fader/Level <ch> 0` | Fader level (dB×100) |
| `MIXER:Current/InCh/Fader/On <ch> 0` | Fader on/off |
| `MIXER:Current/InCh/ToMix/Level <ch> <mix>` | Send level to Mix bus (mix = 0–5) |
| `MIXER:Current/InCh/ToMix/On <ch> <mix>` | Send on/off to Mix bus |

### ST input channels — 2 stereo (index1 = 0–1) ✓

| Address | Description |
|---|---|
| `MIXER:Current/StInCh/Fader/Level <ch> 0` | Fader level |
| `MIXER:Current/StInCh/Fader/On <ch> 0` | Fader on/off |
| `MIXER:Current/StInCh/ToMix/Level <ch> <mix>` | Send level to Mix bus |
| `MIXER:Current/StInCh/ToMix/On <ch> <mix>` | Send on/off to Mix bus |

### FX return channels — 4 (index1 = 0–3) ✓

| Address | Description |
|---|---|
| `MIXER:Current/FxRtnCh/Fader/Level <ch> 0` | Fader level |
| `MIXER:Current/FxRtnCh/Fader/On <ch> 0` | Fader on/off |

### Mix buses — 6 (index1 = 0–5) ✓

| Address | Description |
|---|---|
| `MIXER:Current/Mix/Fader/Level <bus> 0` | Fader level |
| `MIXER:Current/Mix/Fader/On <bus> 0` | Fader on/off |

### Stereo bus ✓

| Address | Description |
|---|---|
| `MIXER:Current/St/Fader/Level 0 0` | Stereo bus fader level |
| `MIXER:Current/St/Fader/On 0 0` | Stereo bus on/off |

---

## Not exposed via RCP

The following were tested and all return `ERROR UnknownAddress` on V3.10:

| Parameter | Why it matters |
|---|---|
| `Matrix/Fader/Level` / `On` | Matrix bus fader — use MMIX/MPRC binary protocol |
| `St/ToMatrix/Level` / `On` / `Pre` | Stereo → Matrix sends — use MMIX/MPRC |
| `InCh/ToMix/Pre` | Send pre/post switching — use MMIX/MPRC |
| `InCh/ToMatrix/Level` / `On` | Input → Matrix sends — use MMIX/MPRC |
| `InCh/Input/Gain` / `Phase` | Head amp gain and phase — use MMIX/MPRC |
| `MuteGroup/On` | Mute group triggers — use MMIX/MPRC |
| `FxBus/Fader/Level` / `On` | FX bus faders — use MMIX/MPRC |
| `InCh/AutoMixer/On` | Automixer — use MMIX/MPRC |
| All DSP parameters | PEQ, GEQ, Comp, Gate, Delay — use MMIX/MPRC |
| DCA | Not implemented in V3.10 firmware |
| Scene recall / store | Not available via RCP — use MMIX/MPRC |

For parameters not exposed by RCP, use the [MMIX/MPRC binary protocol](mmix-mprc-protocol.md) on port 50368.

---

## Related projects

- [bitfocus/companion-module-yamaha-rcp](https://github.com/bitfocus/companion-module-yamaha-rcp) — Bitfocus Companion module with working RCP implementation
- [BrenekH/yamaha-rcp-docs](https://github.com/BrenekH/yamaha-rcp-docs) — RCP documentation (TF-series focused)

# RCP — Remote Control Protocol

Yamaha DM3 exposes a text-based Remote Control Protocol on **TCP port 49280**. No authentication is required. This is the same RCP used across the Yamaha ProAudio range (TF, CL, QL series) but was not officially documented for the DM3 by Yamaha.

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

Returned for invalid addresses (e.g. DCA, which is not exposed).

---

## Value encoding

- **Fader levels**: dB × 100, signed integer. Range `-32768` (−∞ / fully off) to `1000` (+10.00 dB). Unity (0 dB) = `0`.
- **On/Off**: `0` = off, `1` = on.
- **Gain**: dB × 100.

---

## Address reference

Addresses follow the pattern `MIXER:Current/<Collection>/<Parameter>`. Index1 is the channel/bus number (0-based). Index2 is typically `0` (used for stereo pairs on some parameters).

### Input channels

16 mono input channels (index1 = 0–15).

| Address | Description |
|---|---|
| `MIXER:Current/InCh/Fader/Level <ch> 0` | Fader level (dB×100) |
| `MIXER:Current/InCh/Fader/On <ch> 0` | Fader on/off |
| `MIXER:Current/InCh/Input/Gain <ch> 0` | Head amp gain (dB×100, ±24.00 dB) |
| `MIXER:Current/InCh/Input/Phase <ch> 0` | Phase invert (0/1) |
| `MIXER:Current/InCh/ToMix/Level <ch> <mix>` | Send level to Mix bus (mix = 0–5) |
| `MIXER:Current/InCh/ToMix/On <ch> <mix>` | Send on/off to Mix bus |
| `MIXER:Current/InCh/ToMix/Pre <ch> <mix>` | Send Pre/Post (0=Post, 1=Pre) |
| `MIXER:Current/InCh/ToMatrix/Level <ch> <mx>` | Send level to Matrix (mx = 0–1) |
| `MIXER:Current/InCh/ToMatrix/On <ch> <mx>` | Send on/off to Matrix |

### ST input channels

2 stereo input channels (index1 = 0–1).

| Address | Description |
|---|---|
| `MIXER:Current/StInCh/Fader/Level <ch> 0` | Fader level |
| `MIXER:Current/StInCh/Fader/On <ch> 0` | Fader on/off |
| `MIXER:Current/StInCh/ToMix/Level <ch> <mix>` | Send to Mix bus |
| `MIXER:Current/StInCh/ToMatrix/Level <ch> <mx>` | Send to Matrix |

### FX return channels

4 FX return channels (index1 = 0–3).

| Address | Description |
|---|---|
| `MIXER:Current/FxRtnCh/Fader/Level <ch> 0` | Fader level |
| `MIXER:Current/FxRtnCh/Fader/On <ch> 0` | Fader on/off |

### Mix buses

6 mix buses (index1 = 0–5).

| Address | Description |
|---|---|
| `MIXER:Current/Mix/Fader/Level <bus> 0` | Fader level |
| `MIXER:Current/Mix/Fader/On <bus> 0` | Fader on/off |

### Matrix buses

2 matrix buses (index1 = 0–1).

| Address | Description |
|---|---|
| `MIXER:Current/Matrix/Fader/Level <bus> 0` | Fader level |
| `MIXER:Current/Matrix/Fader/On <bus> 0` | Fader on/off |

### Stereo bus

Index1 = 0 (L) or 1 (R) for stereo parameters; use `0 0` for mono level.

| Address | Description |
|---|---|
| `MIXER:Current/St/Fader/Level 0 0` | Stereo bus fader level |
| `MIXER:Current/St/Fader/On 0 0` | Stereo bus on/off |
| `MIXER:Current/St/ToMatrix/Level 0 <mx>` | Stereo → Matrix send level |
| `MIXER:Current/St/ToMatrix/On 0 <mx>` | Stereo → Matrix send on/off |
| `MIXER:Current/St/ToMatrix/Pre 0 <mx>` | Stereo → Matrix Pre/Post (0=Post, 1=Pre) |

### DCA

**Not exposed.** `MIXER:Current/DCA/Fader/Level 0 0` returns `ERROR UnknownAddress`. DCA is confirmed not routable via RCP in V3.10.

### Mute groups

6 mute groups (index1 = 0–5).

| Address | Description |
|---|---|
| `MIXER:Current/MuteGroup/On <group> 0` | Mute group on/off |

---

## Notes on address naming

The exact RCP address strings for a given DM3 firmware version can differ from other Yamaha models. The addresses above were confirmed by live traffic capture on a DM3 running V3.10. The `InCh`/`StInCh`/`FxRtnCh` naming may differ — verify with `nc` if a parameter returns `ERROR UnknownAddress`.

---

## Related projects

- [bitfocus/companion-module-yamaha-rcp](https://github.com/bitfocus/companion-module-yamaha-rcp) — Bitfocus Companion module with working RCP implementation
- [BrenekH/yamaha-rcp-docs](https://github.com/BrenekH/yamaha-rcp-docs) — RCP documentation (TF-series focused)

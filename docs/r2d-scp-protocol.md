# R2D / SCP Protocol (Port 49312)

Port 49312 runs Yamaha's **SCP (Simple Control Protocol)** exposing the **R2D (Remote 2 Device)** namespace. It is a device health and telemetry protocol — not for audio control. All 59 parameters are read-only.

---

## Protocol format

Same line-delimited ASCII as RCP on port 49280:

```
→ get R2D:Profile/ProductName 0 0
← OK get R2D:Profile/ProductName 0 0 "DM3"

→ prmnum
← OK prmnum 59

→ prminfo 1
← OK prminfo 1 "R2D:Profile/ProductName" 1 1 0 17 "DM3" "" string any r 0
```

No authentication required.

---

## Commands

| Command | Format | Returns |
|---|---|---|
| `prmnum` | `prmnum` | Parameter count (59) |
| `prminfo` | `prminfo <id>` | Parameter metadata |
| `get` | `get <address> <x> <y>` | Live parameter value |
| `mtrnum` | `mtrnum` | Meter stream count (2) |
| `mtrinfo` | `mtrinfo <id>` | Meter stream metadata |
| `mtrstart` | `mtrstart <address>` | Start meter push stream |
| `ssnum` | `ssnum` | Snapshot count |

---

## Meter streams

```
→ mtrstart R2D:MeterLevel/A
← OK mtrstart R2D:MeterLevel/A
← NOTIFY mtr R2D:MeterLevel/A level 08 12 1c 26 ... (150 hex bytes, ~10 Hz)
```

| ID | Address | Elements |
|---|---|---|
| 0 | `R2D:MeterLevel/A` | 150 |
| 1 | `R2D:MeterLevel/B` | 150 |

---

## Complete R2D parameter table (live-tested on V3.10)

`prminfo` response format: `id "address" xdim ydim min max "default" "unit" type uitype access scaling`

### Profile

| ID | Address | Live value |
|---|---|---|
| 0 | `R2D:Profile/Manufacturer` | `"Yamaha"` |
| 1 | `R2D:Profile/ProductName` | `"DM3"` |
| 2 | `R2D:Profile/SerialNo` | (blank) |
| 3 | `R2D:Profile/MacAddress` | MAC address |
| 4 | `R2D:Profile/IPAddress` | IP address |
| 5 | `R2D:Profile/DeviceName` | User-set name |
| 6 | `R2D:Profile/DeviceID` | Device ID |
| 7 | `R2D:Profile/Version/Firmware` | `"V3.10a"` |
| 8 | `R2D:Profile/UniqueID` | Unique ID |
| 9 | `R2D:Profile/Version/Data` | Data version |
| 10 | `R2D.DANTE:Profile/Module` | Dante module |
| 11 | `R2D.DANTE:Profile/Capability` | Dante capability flags |
| 12 | `R2D.DANTE:Profile/Version/Firmware` | `"4.2.7.1-4.0.4.8"` |
| 13 | `R2D.DANTE:Profile/DeviceName` | `"Y001-Yamaha-DM3-a4989d"` |
| 14 | `R2D.DANTE:Profile/MacAddress` | Dante MAC (×2) |
| 15 | `R2D.DANTE:Profile/IPAddress` | Dante IP (×2) |
| 16 | `R2D:Profile/Extension/Count` | Extension count |
| 17 | `R2D:Profile/Extension/Value` | Extension value |

### Device status

| ID | Address | Live value |
|---|---|---|
| 18 | `R2D:DevStatus/Power` | Power state |
| 19 | `R2D:DevStatus/RunMode` | `"normal"` |
| 20 | `R2D:DevStatus/Fault` | 0=OK, 1=fault |
| 21 | `R2D:DevStatus/Muted` | Global mute |
| 22 | `R2D:DevStatus/WC/Master/Sync` | Word clock sync |
| 23 | `R2D:DevStatus/WC/Master/Fs` | Sample rate Hz (`96000`) |
| 24 | `R2D:DevStatus/SceneNo` | Current scene (`"B01"`) |

### Monitoring

| ID | Address | Notes |
|---|---|---|
| 27 | `R2D:Mon/IntTemp` | ÷100 = °C (`4210` → 42.1°C) |
| 28 | `R2D:Mon/Battery` | % |
| 29 | `R2D:Mon/Eth/Link` | Ethernet link state |
| 30 | `R2D:Mon/Eth/LinkSpeed` | Link speed code |
| 32 | `R2D.DANTE:Mon/ClockMute` | `"Not muted"` |
| 33 | `R2D.DANTE:Mon/FreqOffset` | ppm |

### Fault registers (0=OK, 1=fault)

| ID | Address |
|---|---|
| 34–38 | `R2D:Fault/Battery`, `Eth/Link`, `Eth/BER`, `WC/Master/Sync`, `WC/DIO/Sync` |
| 39–44 | `R2D.DANTE:Fault/RunStatus`, `Disconnected`, `LinkSpeed`, `Unresolved`, `Fallback`, `Secondary` |

### Statistics

| ID | Address | Unit |
|---|---|---|
| 45 | `R2D:Stats/OnCount` | times |
| 46 | `R2D:Stats/UpTime/Total` | sec |
| 47 | `R2D:Stats/UpTime/Latest` | sec |
| 48 | `R2D:Stats/UpTime/Longest` | sec |
| 52 | `R2D:Stats/Fader/Odometer` | m (×9 faders) |
| 53 | `R2D:Stats/Motor/Odometer` | m (×9 motors) |
| 55 | `R2D:Stats/Switch/Odometer` | times (×43 switches) |
| 56 | `R2D:Stats/Display/Odometer` | sec |

---

## See also

- `docs/firmware-structure.md` — full port table
- `docs/rcp-protocol.md` — audio control on port 49280

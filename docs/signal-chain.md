# DM3 Signal Chain & Routing

Understanding the DM3's internal signal chain is essential for routing decisions — particularly when trying to drive a subwoofer from the main mix.

---

## Signal chain order

Confirmed from `mms_Mixing.xml` in the firmware, which defines the parameter model in processing order.

### Stereo bus

```
Input → PEQ → GEQ → Compressor → Delay → [ToMatrix send] → Fader → Output
```

### Mix bus

```
Input → PEQ → Compressor → Delay → Fader → Output
```

Mix buses have no GEQ and no ToMatrix send point — they are dead-end outputs.

### Input channels (before they reach a bus)

```
HeadAmp → Phase → Gain → Insert → PEQ → Gate → Compressor → Delay → [ToMix / ToMatrix / ToFX sends] → Fader
```

---

## The routing limitation: why you can't do post-fader pre-EQ

The most common request when adding a subwoofer is to route a signal that:
- **Follows the main fader** (level control applies)
- **Has its own EQ** (LPF on the sub, HPF on the tops)

The DM3's architecture makes this impossible in a single bus:

1. **ToMatrix is pre-fader** — the send point comes before the Stereo fader in the chain. Any signal routed to Matrix (or via Matrix to an Omni output) is unaffected by the main Stereo fader.

2. **No post-fader tap in the MPRC patch bay** — the output patch routing (`mms_Processing.xml`) exposes finished bus outputs only. `METERCAT_STEREO_PRE_EQ` and `METERCAT_STEREO_PRE_FADER` DSP tap points exist in the firmware (confirmed in `app_console` strings) but are **metering taps only** — they are not exposed as patchable sources.

3. **DCA groups don't cover buses** — DCA groups on the DM3 only support `InputChannel`, `StInChannel`, and `FxRtnChannel`. Bus outputs (`Mix`, `Stereo`, `Matrix`) cannot be DCA-assigned. This is a confirmed firmware design limit, not a UI restriction.

These are confirmed firmware constraints in V3.10 — not configuration issues or oversights.

---

## Workaround: Mix bus sub setup

The practical solution using available tools:

```
Tops:  Stereo bus → Omni 1/2    (Stereo bus PEQ = HPF)
Sub:   Mix 1 → Omni 4           (Mix 1 PEQ = LPF)
       Fader follower script mirrors Stereo fader → Mix 1 fader
```

### How it works

- All input channels send to both Stereo bus (tops) and Mix 1 (sub)
- Stereo bus PEQ acts as the high-pass filter for the tops
- Mix 1 PEQ acts as the low-pass filter for the sub
- The fader follower script (`dm3-fader-follow.py`) connects to RCP port 49280 and mirrors any Stereo fader movement to Mix 1 in real-time
- Mix 1 fader can be used as a sub trim / independent sub level when needed

### Optional: external crossover via USB insert

Mix 1 supports a USB insert point. If you have an external crossover processor connected via USB, enable Insert on Mix 1 and set it to your USB interface. This gives you DSP-quality crossover processing separate from the PEQ.

### Trade-offs

- Sub has its own Mix 1 fader — useful for live sub trim but requires the fader follower to maintain tracking
- Mix 1 has no GEQ (Stereo bus does) — PEQ-only crossover on the sub path
- Send levels from input channels to Mix 1 are independent of their Stereo send levels — you can balance the sub mix separately

---

## Channel send structure

For reference, the full send matrix per input channel (from `mms_Mixing.xml`):

| Send | Count | Pre/Post switchable | Level controllable |
|---|---|---|---|
| To Mix bus | 6 sends | Yes | Yes |
| To Matrix bus | 2 sends | Yes | Yes |
| To FX bus | 2 sends | Yes | Yes |

Each send has Level, Pan, On, and Pre parameters. Pre/Post switching moves the tap point relative to the channel fader.

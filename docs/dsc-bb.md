# DSC and BB

The DSC solar charge controllers and the BB battery-to-battery chargers share
one protocol on their data port.

## Connection ✅

| Setting | Value |
| --- | --- |
| Baud rate | 9600 |
| Data bits | 8 |
| Parity | none |
| Stop bits | 1 |

A USB-to-TTL serial adapter on the device's data port works. The pinout of
the port is not documented here yet ❓.

The device only answers requests. Both implementations poll every 3 seconds.

## Framing ✅

`FF` separates frames in both directions: every frame starts with `FF`, the
next `FF` (or the end of the transmission) ends it.

After the `FF` comes a register byte:

| Register | Meaning | |
| :- | :- | :-: |
| `E2` | Status | ✅ |
| `E1` | Seen in the stream besides status frames | 🔶 content unknown |

A reader therefore collects bytes up to the next `FF`, or until the line has
been idle for about 150 ms when the last frame is not followed by an `FF`.

## Request ✅

```
FF E2 02 E4
```

| Byte | Value | Meaning | |
| ---: | :- | :- | :-: |
| 0 | `FF` | Frame start | ✅ |
| 1 | `E2` | Register: status | ✅ |
| 2 | `02` | Argument | 🔶 always `02`, meaning unknown |
| 3 | `E4` | Checksum: sum of bytes 1 and 2, lowest 8 bits | 🔶 consistent, only one request ever used |

## Status response

The answer starts with `FF E2`, followed by the data. Offsets below count from
the register byte `E2` (offset 0), as in both implementations. All values are
16 bit big endian.

### DSC (at least 39 bytes from `E2`)

| Offset | Field | Scale | |
| ---: | :- | :- | :-: |
| 0 | Register `E2` | | ✅ |
| 1–2 | Charging current (battery side) | / 10 → A | ✅ |
| 3–4 | Battery voltage | / 100 → V | ✅ |
| 5–8 | ? | | ❓ |
| 9–10 | PV power | W | ✅ |
| 11–12 | PV voltage | / 10 → V | ✅ |
| 13–24 | ? | | ❓ |
| 25–26 | Charged energy | Wh (shown as kWh / 1000) | 🔶 daily or total not known |
| 27–38 | ? | | ❓ |

Charging power is not in the frame: battery voltage × charging current.

### BB (at least 38 bytes from `E2`)

| Offset | Field | Scale | |
| ---: | :- | :- | :-: |
| 0 | Register `E2` | | ✅ |
| 1–2 | ? Changes during operation | | ❓ |
| 3–4 | House battery voltage | / 100 → V, signed | ✅ |
| 5–8 | ? | | ❓ |
| 9–10 | Charging current, flowing into the house battery | / 10 → A | ✅ |
| 11–18 | ? | | ❓ |
| 19–20, 23–24, 25–26 | ? Change during operation | | ❓ |
| 33–34 | Starter battery voltage | / 10 → V, signed | ✅ |
| 37 | ? | | ❓ |

Charging power, as the booster delivers it to the house battery: house battery
voltage × charging current.

The BB offsets 1, 19, 23, 25 and 37 were logged as "changing" by the former
connector while looking for the input current and temperature; their meaning
is not known.

## Caveats

- A data byte with the value `FF` would split a frame. With the value ranges
  above this does not happen for the known fields; unknown fields might ❓.
- DSC and BB answer with the same register. The device type is not part of the
  frame ❓, so the controller has to know which device is connected.

## Example

No raw capture is included yet. `tools/ective.py decode` decodes one once you
have it, and contributions of captures are very welcome.

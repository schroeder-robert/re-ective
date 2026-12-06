# CSI inverters

The CSI pure sine inverters have no data port. They are switched and
monitored through the connector of the optional remote control (RC). This
document describes what is known about that line and how an Arduino bridge
turns it into a serial interface.

## The remote line

### Status pulse train 🔶

The inverter sends its status to the remote control as a train of pulses on
one wire. The remote shows it with its LEDs. One train encodes up to eight
status bits:

| Pulse (HIGH) | Meaning |
| :- | :- |
| shorter than 50 ms | bit = 1 |
| 50–70 ms | bit = 0 |
| longer than 70 ms | end of the train |

The bits are numbered from 1 in the order they arrive. The bridge sends the
byte after every train.

| Bit | Meaning | |
| ---: | :- | :-: |
| 0 | not used (always 0) | 🔶 |
| 1 | ? | ❓ |
| 2 | Bypass (shore power passed through) | ✅ |
| 3 | Inverter running | ✅ |
| 4 | Charging from AC | ✅ |
| 5 | AC input present | ✅ |
| 6 | Fault | ✅ |
| 7 | Solar charging | ✅ |

The former connector also showed bit 0 as "error". With the bridge below it is
never set, because the first pulse lands in bit 1.

### Switching 🔶

The remote switches the inverter with two lines, emulated by the bridge with
two outputs:

| Mode | `power` | `mode` |
| :- | :-: | :-: |
| Off | LOW | LOW |
| UPS | HIGH | HIGH |
| ECO | HIGH | LOW |

How the outputs are coupled to the remote connector (directly, via transistor
or relay) depends on the wiring and is not documented here yet ❓.

### Load 🔶

A load signal is measured with the Arduino's ADC (10 bit, 0–1023) and only
while the inverter is on. It is reported raw. The remote control shows the
load as 5 bars; how the ADC value maps to watts or to the bars is not
calibrated yet ❓.

## Arduino bridge

[`extras/csi_bridge/csi_bridge.ino`](../extras/csi_bridge/csi_bridge.ino)

| Pin | Use |
| :- | :- |
| D2 | Status pulse train in (input with pull-up) |
| D3 | `mode` output |
| D4 | `power` output |
| A0 | Load signal |
| LED | On while the inverter is switched on |

### Serial protocol of the bridge ✅

9600 baud, 8N1, no frame delimiter.

**Host → bridge:** one byte, the mode.

| Byte | Mode |
| :- | :- |
| `00` | Off |
| `01` | UPS |
| `02` | ECO |

**Bridge → host:** 4 bytes, after every decoded pulse train and about 100 ms
after every command.

| Byte | Content |
| ---: | :- |
| 0 | Mode as switched by the bridge: `00` off, `01` UPS, `02` ECO |
| 1 | Status bits as above |
| 2–3 | Load, ADC value 0–1023, big endian (0 when off) |

Frames follow each other at least ~70 ms apart, the 4 bytes of one frame take
about 4 ms. A reader separates frames by the pause between them (e.g. a new
frame after more than 30 ms of silence) and resynchronises by checking that
byte 0 is 0–2 and the load is at most 1023.

### Pitfalls

- **Reset on connect:** most Arduino boards reset when the host opens the
  serial port (DTR). All outputs go LOW, which switches the inverter off. Either
  disable the auto reset (10 µF between RESET and GND on many boards) or let the
  host send the wanted mode again a few seconds after opening the port, as
  ha-ective does.
- **Idle line:** `pulseIn()` returns 0 after its 1 s timeout when no pulse
  comes, which the sketch counts as a 1 bit. A train of real pulses after an
  idle period may therefore start with stale bits ❓.
- **Bit 8:** a ninth pulse in a train would overflow the byte and is lost.

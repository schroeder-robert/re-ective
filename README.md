# re-ective

Reverse engineering of the data interfaces of Ective camper electronics:

- **DSC** solar charge controllers (MPPT)
- **BB** battery-to-battery chargers (charging boosters)
- **CSI** pure sine inverters (status line of the remote control)

This is the result of logging and of running two implementations against real
devices for several years. It is not official and not complete. Corrections
and new findings are very welcome: open an issue or a pull request, ideally
with a capture of the bytes.

## Contents

| Document | What it covers |
| --- | --- |
| [docs/dsc-bb.md](docs/dsc-bb.md) | Serial protocol of DSC and BB: request, framing, status fields |
| [docs/csi.md](docs/csi.md) | CSI remote control line: pulse coding, status bits, switching, load |
| [docs/open-questions.md](docs/open-questions.md) | What is not understood yet |
| [tools/ective.py](tools/ective.py) | Build the request and decode status frames on the command line |
| [extras/csi_bridge](extras/csi_bridge/csi_bridge.ino) | Arduino sketch that turns the CSI remote line into a serial interface |

## Confidence

Every field in these documents is marked:

| Mark | Meaning |
| --- | --- |
| ✅ | Used in a working implementation against a real device |
| 🔶 | Observed or plausible, but not verified in all situations |
| ❓ | Unknown or a guess |

## Quick reference

**DSC / BB** – 9600 baud, 8N1, `FF` separates frames:

```
▶  FF E2 02 E4              request status (register E2, checksum E2+02)
◀  FF E2 <data …>           status, 16 bit big endian fields
```

| Device | Field | Offset (from `E2`) | Scale |
| --- | --- | ---: | --- |
| DSC | Charging current | 1 | / 10 A |
| DSC | Battery voltage | 3 | / 100 V |
| DSC | PV power | 9 | W |
| DSC | PV voltage | 11 | / 10 V |
| DSC | Charged energy | 25 | Wh |
| BB | House battery voltage | 3 | / 100 V |
| BB | Charging current (into the house battery) | 9 | / 10 A |
| BB | Starter battery voltage | 33 | / 10 V |

**CSI** – no data port. The remote control line carries the status as a pulse
train; an Arduino decodes it and switches the inverter, see
[docs/csi.md](docs/csi.md).

## Implementations

- [ha-ective](https://github.com/schroeder-robert/ha-ective): Home Assistant
  integration (Python), see `custom_components/ective/protocol.py`.
- [vantelligence_connector](https://github.com/schroeder-robert/vantelligence_connector):
  the former MQTT add-on (JavaScript), `src/modules/Ective_DSC.js`,
  `Ective_BB.js`, `Ective_CSI.js`.

## Disclaimer

Use at your own risk. The CSI switches mains voltage; work on its wiring only
with the inverter disconnected from the battery and from shore power. Ective is
a trademark of its owner; this project is not affiliated with or endorsed by
Ective.

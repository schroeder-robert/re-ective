# Open questions

Captures that answer any of these are very welcome. Most useful are raw bytes
together with what the device's display or remote showed at that moment.

## DSC and BB

- **Raw example frames.** None are included yet.
- **Unknown fields** of the status frame, see [dsc-bb.md](dsc-bb.md). Likely
  candidates: input current of the BB, temperatures, charging phase, error
  codes, the configured battery type.
- **Charged energy (DSC offset 25):** daily or total, and when it resets.
- **Argument `02` of the request** and other registers than `E2`. Is there a
  command to change settings (battery type, charging voltages)?
- **Register `E1`:** content of the frames the device sends besides the status.
- **Data port pinout** and voltage levels (TTL or RS232) per model.
- **Models:** which DSC and BB variants (sizes, generations) use this protocol.

## CSI

- **Bit 1** of the status byte.
- **Load calibration:** ADC value → watts, and how the remote derives its
  5 bars. Measurements with a known load (e.g. a 1000 W heater) would solve it.
- **Wiring** between the bridge and the remote connector: pinout of the
  connector, voltage levels, and how the outputs drive the switch lines.
- **Error codes:** does the pulse train carry more than one byte, for example
  for the type of fault?
- **Charging settings** (AC charge current, battery type): can they be set
  through the remote line at all?

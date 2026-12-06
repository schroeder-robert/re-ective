#!/usr/bin/env python3
"""Build requests and decode Ective frames (no dependencies).

Examples:
    ective.py request                       # FF E2 02 E4
    ective.py decode dsc "<captured bytes>"  # with or without the leading FF
    ective.py decode bb  "<captured bytes>"
    ective.py decode csi "01 18 01 2C"      # 4 byte frame of the Arduino bridge
    ective.py dump "<captured bytes>"        # every 16 bit word, to look for fields

Reading from a port, e.g. with pyserial:
    s = serial.Serial("/dev/ttyUSB0", 9600, timeout=1); s.write(bytes.fromhex("FF E2 02 E4")); print(s.read(64).hex(" "))
"""

from __future__ import annotations

import argparse
import sys

DELIMITER = 0xFF
REGISTER_STATUS = 0xE2
CSI_MODES = {0: "off", 1: "UPS", 2: "ECO"}
CSI_BITS = {
    1: "? (bit 1)",
    2: "bypass",
    3: "inverter",
    4: "AC charge",
    5: "AC in",
    6: "fault",
    7: "solar charge",
}


def request(register: int = REGISTER_STATUS, argument: int = 0x02) -> bytes:
    """Request frame: FF, register, argument, sum of both."""
    return bytes((DELIMITER, register, argument, (register + argument) & 0xFF))


def u16(d: bytes, o: int) -> int:
    return int.from_bytes(d[o : o + 2], "big")


def i16(d: bytes, o: int) -> int:
    return int.from_bytes(d[o : o + 2], "big", signed=True)


def strip(frame: bytes) -> bytes:
    """Drop a leading FF so that offset 0 is the register byte."""
    return frame[1:] if frame[:1] == bytes((DELIMITER,)) else frame


def decode_dsc(d: bytes) -> list[str]:
    if len(d) < 13:
        return [f"too short for DSC: {len(d)} bytes from the register"]
    voltage, current = u16(d, 3) / 100, u16(d, 1) / 10
    lines = [
        f"battery voltage   {voltage:.2f} V",
        f"charging current  {current:.1f} A",
        f"charging power    {round(voltage * current)} W (calculated)",
        f"PV voltage        {u16(d, 11) / 10:.1f} V",
        f"PV power          {u16(d, 9)} W",
    ]
    if len(d) >= 27:
        lines.append(f"charged energy    {u16(d, 25)} Wh")
    return lines


def decode_bb(d: bytes) -> list[str]:
    if len(d) < 11:
        return [f"too short for BB: {len(d)} bytes from the register"]
    voltage, current = i16(d, 3) / 100, u16(d, 9) / 10
    lines = [
        f"house battery     {voltage:.2f} V",
        f"charging current  {current:.1f} A (into the house battery)",
        f"charging power    {round(voltage * current)} W (calculated)",
    ]
    if len(d) >= 35:
        lines.append(f"starter battery   {i16(d, 33) / 10:.1f} V")
    return lines


def decode_csi(d: bytes) -> list[str]:
    if len(d) != 4:
        return [f"a bridge frame has 4 bytes, got {len(d)}"]
    load = d[2] << 8 | d[3]
    active = [name for bit, name in CSI_BITS.items() if d[1] >> bit & 1]
    return [
        f"mode    {d[0]} ({CSI_MODES.get(d[0], 'invalid')})",
        f"status  {d[1]:08b}: {', '.join(active) or 'none'}",
        f"load    {load} of 1023 ({load * 100 / 1023:.1f} %)"
        + ("" if load <= 1023 else " INVALID"),
    ]


def dump(d: bytes) -> list[str]:
    """Every 16 bit big endian word at every offset, for finding fields."""
    return [
        f"{o:3d}  {d[o]:02X} {d[o + 1]:02X}  u16 {u16(d, o):6d}  i16 {i16(d, o):6d}"
        for o in range(len(d) - 1)
    ]


def parse(values: list[str]) -> bytes:
    return bytes.fromhex(" ".join(values).replace(",", " "))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="action", required=True)
    r = sub.add_parser("request", help="build a request frame")
    r.add_argument("--register", default="E2", help="register in hex (default E2)")
    r.add_argument("--argument", default="02", help="argument in hex (default 02)")
    d = sub.add_parser("decode", help="decode a frame")
    d.add_argument("device", choices=["dsc", "bb", "csi"])
    d.add_argument("frame", nargs="+", help="bytes in hex")
    u = sub.add_parser("dump", help="list every 16 bit word of a frame")
    u.add_argument("frame", nargs="+", help="bytes in hex")
    sub.add_parser("selftest", help="check the tool against constructed frames")
    args = parser.parse_args()

    if args.action == "request":
        print(request(int(args.register, 16), int(args.argument, 16)).hex(" ").upper())
    elif args.action == "decode":
        frame = parse(args.frame)
        if args.device == "csi":
            print("\n".join(decode_csi(frame)))
        else:
            data = strip(frame)
            if data[:1] != bytes((REGISTER_STATUS,)):
                print(
                    f"warning: register is {data[:1].hex().upper() or 'missing'}, not E2"
                )
            print(
                "\n".join(decode_dsc(data) if args.device == "dsc" else decode_bb(data))
            )
    elif args.action == "dump":
        print("\n".join(dump(strip(parse(args.frame)))))
    else:
        return selftest()
    return 0


def selftest() -> int:
    """Constructed frames (not captures): check offsets and scaling."""
    dsc = bytearray(39)
    dsc[0] = REGISTER_STATUS
    dsc[1:3] = (123).to_bytes(2, "big")  # 12.3 A
    dsc[3:5] = (1350).to_bytes(2, "big")  # 13.50 V
    dsc[9:11] = (180).to_bytes(2, "big")  # 180 W
    dsc[11:13] = (385).to_bytes(2, "big")  # 38.5 V
    dsc[25:27] = (1234).to_bytes(2, "big")  # 1234 Wh
    bb = bytearray(38)
    bb[0] = REGISTER_STATUS
    bb[3:5] = (1380).to_bytes(2, "big")
    bb[9:11] = (250).to_bytes(2, "big")
    bb[33:35] = (139).to_bytes(2, "big")
    checks = [
        (request(), bytes.fromhex("FF E2 02 E4")),
        ("166 W" in decode_dsc(bytes(dsc))[2], True),
        ("38.5 V" in decode_dsc(bytes(dsc))[3], True),
        ("1234 Wh" in decode_dsc(bytes(dsc))[5], True),
        ("345 W" in decode_bb(bytes(bb))[2], True),
        ("13.9 V" in decode_bb(bytes(bb))[3], True),
        ("bypass" in decode_csi(bytes((1, 0b00011100, 1, 44)))[1], True),
    ]
    failed = sum(a != b for a, b in checks)
    print("ok" if not failed else f"{failed} check(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

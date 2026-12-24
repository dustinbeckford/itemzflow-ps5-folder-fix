#!/usr/bin/env python3
"""Patch Itemzflow 1.14's ItemzCore.self so it runs as an unpacked folder app.

Usage: python patch_itemzcore.py ItemzCore.self ItemzCore.patched.self

The input file is never changed. See README.md for why each step is needed.
"""
import argparse
import hashlib
import re
import struct
import sys

SHA_IN = "537be68bddee3046a5708a085bafe8b9a996813269a094405b07b60a994ddedb"
SHA_OUT = "57f876b7c4a6bb0b584ce4febaf3ea8078d8ebc509aacc595ff5f6b042901ffd"

OLD = b"/mnt/sandbox/pfsmnt/ITEM00001-app0"   # exists only for an installed pkg
NEW = b"/mnt/sandbox/ITEM00001_000/app0"      # exists for a folder app too
GAP = len(OLD) - len(NEW)

# Main code segment of this exact build: file offset and size. It is loaded at
# address 0, so address = file offset - SEG_OFF.
SEG_OFF, SEG_SIZE = 0x3330, 0x54FA30

# Itemzflow may copy these files. Its copy code counts slashes, so these paths
# must be shortened for real instead of padded with extra slashes.
COPIED = (b"/assets/PS5_Apps.db", b"/assets/plugins/",
          b"/assets/shortcut_icons/", b"/dumper/")

# lea reg, [rip + disp32]
LEA = re.compile(rb"(?s)(?=\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....))")


def patch(data):
    out = bytearray(data)
    shortened = {}  # address of string -> its original length
    padded = 0
    for m in re.finditer(re.escape(OLD) + rb"/[^\0]*", data):
        start, text = m.start(), m.group()
        tail = text[len(OLD):]
        if any(name in tail for name in COPIED):
            new = NEW + tail + b"\0" * GAP
            shortened[start - SEG_OFF] = len(text)
        else:
            new = NEW + b"/" * GAP + tail
            padded += 1
        out[start:start + len(text)] = new

    # The compiler stored each string's length beside its use: correct it.
    fixed = dict.fromkeys(shortened, 0)
    for m in LEA.finditer(data[SEG_OFF:SEG_OFF + SEG_SIZE]):
        after = m.start() + 6
        target = after + struct.unpack("<i", m.group(1))[0]
        if target not in shortened:
            continue
        length = shortened[target]
        pos = data.find(b"\xba" + struct.pack("<I", length),
                        SEG_OFF + after, SEG_OFF + after + 24)
        if pos < 0:
            sys.exit(f"No stored length found near {m.start():#x}. Nothing written.")
        struct.pack_into("<I", out, pos + 1, length - GAP)
        fixed[target] += 1
    if not all(fixed.values()):
        sys.exit("A shortened path is never used directly. Nothing written.")
    return bytes(out), padded, len(shortened), sum(fixed.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input")
    ap.add_argument("output")
    args = ap.parse_args()

    with open(args.input, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    if sha == SHA_OUT:
        sys.exit("This file is already patched.")
    if sha != SHA_IN:
        sys.exit(f"This is not ItemzCore.self from Itemzflow 1.14.\n"
                 f"  expected {SHA_IN}\n  got      {sha}\n"
                 "If you copied it from a PS5 over FTP, the server may have "
                 "converted it. Use the file unpacked from the pkg.")
    out, padded, shortened, lengths = patch(data)
    if hashlib.sha256(out).hexdigest() != SHA_OUT:
        sys.exit("The result is not the tested file. Nothing written.")
    try:
        with open(args.output, "xb") as f:
            f.write(out)
    except FileExistsError:
        sys.exit(f"{args.output} already exists. Choose another name.")
    print(f"{padded} paths padded, {shortened} shortened, {lengths} lengths corrected.")
    print(f"Wrote {args.output}, identical to the tested build.")


if __name__ == "__main__":
    main()

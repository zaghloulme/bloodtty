#!/usr/bin/env python3
import json
import zlib
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    source = root / "assets/ghostty_docs.jsonl"
    output = root / "assets/ghostty_docs.z"
    options = bytearray()
    actions = bytearray()
    for line in source.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        record = row["key"].encode("utf-8") + b"\x00" + row["doc"].encode("utf-8") + b"\x00"
        if row["kind"] == "option":
            options.extend(record)
        elif row["kind"] == "action":
            actions.extend(record)
        else:
            raise ValueError(row["kind"])
    raw = bytes(options) + b"\x1e" + bytes(actions)
    comp = zlib.compressobj(9, zlib.DEFLATED, 15, 9, zlib.Z_DEFAULT_STRATEGY)
    packed = comp.compress(raw) + comp.flush()
    output.write_bytes(packed)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
import argparse
import hashlib
import os
import sys
import time


def _rol(value, bits):
    return ((value << bits) | (value >> (32 - bits))) & 0xFFFFFFFF


def md4_pure(data):
    msg = bytearray(data)
    bit_len = len(msg) * 8
    msg.append(0x80)
    while len(msg) % 64 != 56:
        msg.append(0)
    msg += bit_len.to_bytes(8, "little")
    h0, h1, h2, h3 = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476
    for offset in range(0, len(msg), 64):
        x = [int.from_bytes(msg[offset + 4 * i:offset + 4 * i + 4], "little") for i in range(16)]
        a, b, c, d = h0, h1, h2, h3
        for i in range(16):
            s = (3, 7, 11, 19)[i % 4]
            if i % 4 == 0:
                a = _rol((a + ((b & c) | (~b & d)) + x[i]) & 0xFFFFFFFF, s)
            elif i % 4 == 1:
                d = _rol((d + ((a & b) | (~a & c)) + x[i]) & 0xFFFFFFFF, s)
            elif i % 4 == 2:
                c = _rol((c + ((d & a) | (~d & b)) + x[i]) & 0xFFFFFFFF, s)
            else:
                b = _rol((b + ((c & d) | (~c & a)) + x[i]) & 0xFFFFFFFF, s)
        for i in range(16):
            k = (i % 4) * 4 + i // 4
            s = (3, 5, 9, 13)[i % 4]
            if i % 4 == 0:
                a = _rol((a + ((b & c) | (b & d) | (c & d)) + x[k] + 0x5A827999) & 0xFFFFFFFF, s)
            elif i % 4 == 1:
                d = _rol((d + ((a & b) | (a & c) | (b & c)) + x[k] + 0x5A827999) & 0xFFFFFFFF, s)
            elif i % 4 == 2:
                c = _rol((c + ((d & a) | (d & b) | (a & b)) + x[k] + 0x5A827999) & 0xFFFFFFFF, s)
            else:
                b = _rol((b + ((c & d) | (c & a) | (d & a)) + x[k] + 0x5A827999) & 0xFFFFFFFF, s)
        order = (0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15)
        for i in range(16):
            k = order[i]
            s = (3, 9, 11, 15)[i % 4]
            if i % 4 == 0:
                a = _rol((a + (b ^ c ^ d) + x[k] + 0x6ED9EBA1) & 0xFFFFFFFF, s)
            elif i % 4 == 1:
                d = _rol((d + (a ^ b ^ c) + x[k] + 0x6ED9EBA1) & 0xFFFFFFFF, s)
            elif i % 4 == 2:
                c = _rol((c + (d ^ a ^ b) + x[k] + 0x6ED9EBA1) & 0xFFFFFFFF, s)
            else:
                b = _rol((b + (c ^ d ^ a) + x[k] + 0x6ED9EBA1) & 0xFFFFFFFF, s)
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
    return b"".join(v.to_bytes(4, "little") for v in (h0, h1, h2, h3))


def md4(data):
    try:
        h = hashlib.new("md4")
        h.update(data)
        return h.digest()
    except Exception:
        return md4_pure(data)


def rfc1123(ts):
    tm = time.gmtime(ts)
    days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    return "%s, %02d %s %04d %02d:%02d:%02d +0000" % (
        days[tm.tm_wday], tm.tm_mday, months[tm.tm_mon - 1], tm.tm_year,
        tm.tm_hour, tm.tm_min, tm.tm_sec,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate a zsync control file")
    parser.add_argument("-u", "--url", default=None, help="URL header (default: basename)")
    parser.add_argument("-o", "--output", default=None, help="Output file (default: FILE.zsync)")
    parser.add_argument("file")
    args = parser.parse_args()

    path = args.file
    try:
        st = os.stat(path)
    except OSError as exc:
        print("make-zsync.py: %s" % exc, file=sys.stderr)
        return 1
    size = st.st_size
    if size <= 0:
        print("make-zsync.py: refusing to generate zsync for empty file: %s" % path, file=sys.stderr)
        return 1
    if size <= 100 * 1024 * 1024:
        blocksize = 2048
    elif size <= 512 * 1024 * 1024:
        blocksize = 4096
    else:
        blocksize = 8192
    if args.url is not None:
        url = args.url
    else:
        url = os.path.basename(path)
    filename = os.path.basename(path)
    out_path = args.output or (path + ".zsync")
    sha1 = hashlib.sha1()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            sha1.update(chunk)
    headers = (
        "zsync: 0.6.2\n"
        "Filename: %s\n"
        "MTime: %s\n"
        "Blocksize: %d\n"
        "Length: %d\n"
        "Hash-Lengths: 2,4,16\n"
        "URL: %s\n"
        "SHA-1: %s\n"
        "\n"
    ) % (filename, rfc1123(st.st_mtime), blocksize, size, url, sha1.hexdigest())
    pad = b"\x00" * blocksize
    with open(path, "rb") as src, open(out_path, "wb") as dst:
        dst.write(headers.encode("utf-8"))
        while True:
            block = src.read(blocksize)
            if not block:
                break
            if len(block) < blocksize:
                block = block + pad[len(block):]
            a = sum(block) & 0xFFFF
            b = 0
            weight = blocksize
            for value in block:
                b += weight * value
                weight -= 1
            b &= 0xFFFF
            dst.write(a.to_bytes(2, "big"))
            dst.write(b.to_bytes(2, "big"))
            dst.write(md4(block))
    print("zsync: %s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())

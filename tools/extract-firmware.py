#!/usr/bin/env python3
"""
Yamaha DM3/DM5 firmware extractor.
Unpacks the #YAMAHA MBDFArchive container format: zlib → gzip → tar → directory.

Usage: python3 extract-firmware.py <firmware.bin> [output-dir]

The firmware binary is Yamaha's copyrighted property. This tool is for device
owners to inspect firmware they already hold — do not redistribute firmware files.
"""

import sys
import os
import zlib
import gzip
import tarfile
import io
import struct


MBDF_MAGIC = b'#YAMAHA MBDFArchive'
ZLIB_OFFSET = 0xac


def read_cstring(data, offset):
    end = data.index(b'\x00', offset)
    return data[offset:end].decode('ascii', errors='replace')


def extract(fw_path, out_dir):
    with open(fw_path, 'rb') as f:
        fw = f.read()

    if not fw.startswith(MBDF_MAGIC):
        sys.exit(f'Not a valid MBDFArchive: magic not found in {fw_path}')

    product  = read_cstring(fw, 0x24)
    # Version at 0x34: 'V' + major byte + minor byte  (e.g. V\x03\x0a → V3.10)
    version  = f'V{fw[0x35]}.{fw[0x36]:02d}'
    checksum = fw[0x38:0x48].hex()

    print(f'Product:  {product}')
    print(f'Version:  {version}')
    print(f'Checksum: {checksum}  (algorithm unknown)')
    print()

    # Outer zlib at 0xac
    try:
        zlib_data = zlib.decompress(fw[ZLIB_OFFSET:])
    except zlib.error as e:
        sys.exit(f'zlib decompression failed: {e}')

    # Inner gzip
    try:
        with gzip.open(io.BytesIO(zlib_data)) as gz:
            tar_data = gz.read()
    except Exception as e:
        sys.exit(f'gzip decompression failed: {e}')

    # Extract tar
    os.makedirs(out_dir, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar_data)) as tar:
        members = tar.getmembers()
        print(f'Extracting {len(members)} files to {out_dir}/')
        tar.extractall(out_dir)
        for m in sorted(members, key=lambda x: x.name):
            size = f'{m.size:>10,}' if m.isfile() else '          '
            print(f'  {size}  {m.name}')

    print(f'\nDone.')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(f'Usage: {sys.argv[0]} <firmware.bin> [output-dir]')
        sys.exit(1)

    fw_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(fw_path)[0] + '_extracted'
    extract(fw_path, out_dir)

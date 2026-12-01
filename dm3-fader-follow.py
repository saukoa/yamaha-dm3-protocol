#!/usr/bin/env python3
"""
DM3 Fader Follower
Mirrors the Stereo bus fader to Mix 1 (sub) via Yamaha RCP on port 49280.
Runs as a daemon — reconnects automatically if the DM3 reboots.
"""

import socket
import time
import logging
import sys

DM3_IP   = '192.168.x.x'   # <-- set your DM3 IP here
DM3_PORT = 49280

# Which fader to follow (source) and which to mirror (target)
SOURCE_ADDR = 'MIXER:Current/St/Fader/Level 0 0'
TARGET_ADDR = 'MIXER:Current/Mix/Fader/Level 0 0'

# Trim offset in dB×100 (e.g. -300 = sub runs 3dB lower than mains)
TRIM_OFFSET = 0

RECONNECT_DELAY = 5  # seconds between reconnect attempts

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s  %(levelname)s  %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger('dm3-follow')


def clamp(value, lo=-32768, hi=1000):
    return max(lo, min(hi, value))


def run():
    while True:
        sock = None
        try:
            log.info(f'Connecting to {DM3_IP}:{DM3_PORT}...')
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((DM3_IP, DM3_PORT))
            sock.settimeout(None)
            log.info('Connected.')

            buf = b''
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    raise ConnectionResetError('DM3 closed connection')
                buf += chunk
                while b'\n' in buf:
                    line, buf = buf.split(b'\n', 1)
                    handle(sock, line.decode('ascii', errors='replace').strip())

        except (OSError, ConnectionResetError, socket.timeout) as e:
            log.warning(f'Connection lost: {e}. Retrying in {RECONNECT_DELAY}s...')
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass
            time.sleep(RECONNECT_DELAY)


def handle(sock, line):
    # Format: NOTIFY set MIXER:Current/St/Fader/Level 0 0 <value>
    if not line.startswith('NOTIFY set '):
        return
    parts = line.split()
    if len(parts) < 6:
        return
    addr = ' '.join(parts[2:5])
    if addr != SOURCE_ADDR:
        return
    try:
        value = int(parts[5])
    except ValueError:
        return

    target_value = clamp(value + TRIM_OFFSET)
    cmd = f'set {TARGET_ADDR} {target_value}\n'
    sock.sendall(cmd.encode('ascii'))
    log.info(f'Stereo {value/100:+.2f} dB  →  Mix1 {target_value/100:+.2f} dB')


if __name__ == '__main__':
    run()

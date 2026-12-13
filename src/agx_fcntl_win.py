#!/usr/bin/env python3
"""Windows shim for the POSIX-only `fcntl` module (used by agx).

agx only ever calls `fcntl.flock(fd, LOCK_EX)` and `fcntl.flock(fd, LOCK_UN)`.
This shim maps them to `msvcrt.locking` byte-range locks. Any failure degrades
to a no-op so the CLI keeps working — agx's atomic `os.replace` writes still
protect file integrity.
"""

from __future__ import annotations

import msvcrt

LOCK_SH = 1
LOCK_EX = 2
LOCK_NB = 4
LOCK_UN = 8

_NBYTES = 1  # single-byte region; may lie beyond EOF, which Windows allows


def flock(fd: int, operation: int) -> None:
    if operation & LOCK_UN:
        try:
            msvcrt.locking(fd, msvcrt.LK_UNLCK, _NBYTES)
        except OSError:
            pass
        return
    mode = msvcrt.LK_NBLCK if (operation & LOCK_NB) else msvcrt.LK_LOCK
    try:
        msvcrt.locking(fd, mode, _NBYTES)
    except OSError:
        if operation & LOCK_NB:
            raise
        # LK_LOCK already retried for ~10s; continue unlocked rather than hang the CLI

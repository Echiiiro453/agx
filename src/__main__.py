#!/usr/bin/env python3
"""Single-file executable archive entrypoint for gagent (PEP 441 zipapp)."""

from __future__ import annotations

import gemini_agent


def _entry() -> int:
    return gemini_agent.main()


if __name__ == "__main__":
    raise SystemExit(_entry())

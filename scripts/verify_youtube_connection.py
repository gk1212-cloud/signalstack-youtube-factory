#!/usr/bin/env python3
"""Check whether GitHub -> YouTube OAuth secrets are configured and valid (1 API quota unit)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uploader.youtube_uploader import verify_youtube_connection


def main() -> int:
    result = verify_youtube_connection()
    print(json.dumps(result, indent=2))
    return 0 if result.get("connected") else 1


if __name__ == "__main__":
    raise SystemExit(main())

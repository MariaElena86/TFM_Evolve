from __future__ import annotations

import sys

from acciguard.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["check-drift", *sys.argv[1:]]))

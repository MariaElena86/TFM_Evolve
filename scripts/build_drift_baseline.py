from __future__ import annotations

import sys

from acciguard.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["build-baseline", *sys.argv[1:]]))

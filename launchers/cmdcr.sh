#!/bin/sh
CMDCR_DIR="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$CMDCR_DIR/cmdcr.py" "$@"
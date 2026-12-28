#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
python3 "$here/verify.py" "$PWD"

#!/usr/bin/env bash
# Only the Bachata owner may sign a release. This repository never loads credentials.
set -euo pipefail
echo 'Use the unsigned owner artifact and the official Bachata signing process.' >&2
echo 'Run python3 scripts/verify_owner.py on the signed APK before distribution.' >&2
exit 1

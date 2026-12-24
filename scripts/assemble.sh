#!/usr/bin/env bash
# The standard build produces only the owner-signable v0.2.8 GitHub edition.
set -euo pipefail
cd "$(dirname "$0")/.."
exec bash scripts/assemble-owner.sh

#!/usr/bin/env bash
# L00-01 broken fixture: simulates an unreachable Docker CLI via isolated PATH.
set -Eeuo pipefail

env PATH="/nonexistent" bash "$(dirname "$0")/../validation/preflight.sh"

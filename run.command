#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

./compose-desktop/run.command

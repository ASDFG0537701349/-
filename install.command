#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

chmod +x compose-desktop/install.command compose-desktop/run.command
./compose-desktop/install.command

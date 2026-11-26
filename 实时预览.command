#!/bin/sh
cd "$(dirname "$0")"
export ASTRO_TELEMETRY_DISABLED=1
node node_modules/astro/astro.js dev --host 127.0.0.1 --port 4323 --open /zh/

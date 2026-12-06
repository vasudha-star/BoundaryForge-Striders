#!/bin/bash
set -euo pipefail

cd /app
git apply --check /solution/implementation.patch
git apply /solution/implementation.patch

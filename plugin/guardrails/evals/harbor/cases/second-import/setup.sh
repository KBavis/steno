#!/usr/bin/env bash
set -euo pipefail
harbor="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
bash "$harbor/setup.sh"
cp "$harbor"/starts/second-import/*.py reports/
cd reports && git add -A && git -c user.name=Robin -c user.email=robin@example.com commit -qm "Make every list in one nightly job"

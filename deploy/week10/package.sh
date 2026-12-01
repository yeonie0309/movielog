#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT/movie-backend"
node -e 'if (process.versions.node.split(".")[0] !== "24") throw new Error("Use Node 24 on local and EC2")'
npm ci --include=dev
npm test
npm run lint
mkdir -p "$ROOT/deploy/week10/.local"
COPYFILE_DISABLE=1 tar --no-xattrs -czf "$ROOT/deploy/week10/.local/backend.tar.gz" dist package.json package-lock.json
printf 'Built dist and locked production dependency manifest; no env files included.\n'

#!/usr/bin/env bash
# Free local verification of a committed revision, independent of GitHub Actions.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
base=5658473cf8814459bf89000ce373b20ed0b4eb37
rev="$(git rev-parse HEAD)"
out="$root/evidence/local-$(date -u +%Y%m%dT%H%M%SZ)-$$"
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
exec > >(tee "$out/build.log") 2>&1
echo "Evidence $out"
echo "Local revision $rev"
echo "Upstream $base"
node --version
npm --version
git archive "$rev" | tar -xf - -C "$tmp"
mkdir "$tmp/app"
if [[ -n "${1:-}" ]]; then
  git -C "$1" archive "$base" | tar -xf - -C "$tmp/app"
else
  git clone --quiet --depth 1 --branch v20.2.0 https://github.com/juice-shop/juice-shop.git "$tmp/upstream"
  test "$(git -C "$tmp/upstream" rev-parse HEAD)" = "$base"
  git -C "$tmp/upstream" archive "$base" | tar -xf - -C "$tmp/app"
fi
cd "$tmp"
python3 apply.py app
cd app
export NG_CLI_ANALYTICS=false NG_BUILD_MAX_WORKERS=2
npm ci --package-lock=true --ignore-scripts --no-fund --no-audit
(cd frontend && npm ci --package-lock=true --ignore-scripts --no-fund --no-audit)
npm run build:server
(cd frontend && ./node_modules/.bin/ng build --configuration production)
node --test --test-force-exit --test-reporter=spec ../qa/controls.cjs | tee "$out/controls.log"
shasum -a 256 build/app.js frontend/dist/frontend/main*.js | tee "$out/build.sha256"
printf '%s\n' "$rev" "$base" > "$out/revision.txt"
echo 'LOCAL VERIFICATION PASSED'

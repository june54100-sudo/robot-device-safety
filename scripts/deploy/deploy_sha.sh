#!/bin/sh
# Deploy one commit to Vercel production from a clean export (no uncommitted files).
# Usage: sh scripts/deploy/deploy_sha.sh <sha>   (called by .git/hooks/pre-push)
set -e
SHA="$1"
ROOT="$(git rev-parse --show-toplevel)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
echo "[$(date '+%F %T')] deploy $SHA"
git -C "$ROOT" archive "$SHA" | tar -x -C "$TMP"
mkdir -p "$TMP/.vercel" && cp "$ROOT/.vercel/project.json" "$TMP/.vercel/"
cd "$TMP"
# Korean Windows hostname breaks the Vercel CLI; preload forces an ASCII hostname.
NODE_OPTIONS="--require $ROOT/scripts/deploy/ascii-host.cjs" npx -y vercel@69.2.0 deploy --prod --yes
echo "[$(date '+%F %T')] done $SHA"

#!/bin/bash
# Build + deploy Refresh Marketing News pe Cloudflare Pages.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [ -f "$DIR/.env" ]; then
  set -a
  source "$DIR/.env"
  set +a
else
  echo "Lipsește .env — vezi .env.example (CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID)" >&2
  exit 1
fi

if [ -z "${CLOUDFLARE_API_TOKEN:-}" ] || [ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]; then
  echo "CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID lipsesc din .env" >&2
  exit 1
fi

echo "== build_site.py =="
python3 build_site.py

echo "== wrangler pages deploy =="
npx --yes wrangler@latest pages deploy dist/ \
  --project-name=refresh-marketing-news \
  --branch=main

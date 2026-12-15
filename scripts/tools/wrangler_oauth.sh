#!/usr/bin/env bash
# wrangler_oauth.sh — 用 .tools/home 的 OAuth 身份跑 wrangler（Worker 部署用）
#
# 2026-12-15 修复的坑：
#  1) 直接跑 wrangler 时 HOME=~kerrychu → 用的是已过期/未登录的 ~/.wrangler → "Not logged in"
#  2) .secrets/cf_token 这个 API token 已失效（whoami: Failed to retrieve account IDs）→ 不要用
#  3) 可用身份 = .tools/home 下的 OAuth（kerrysmith134@gmail.com，scopes 含 workers_scripts:write / d1:write）
#
# 用法：bash scripts/tools/wrangler_oauth.sh whoami
#       cd 06-site/anari-new-site/workers && bash ../../../scripts/tools/wrangler_oauth.sh deploy
set -u
OPS="$(cd "$(dirname "$0")/../.." && pwd)"
export HOME="$OPS/.tools/home"
unset CLOUDFLARE_API_TOKEN 2>/dev/null || true
exec "$OPS/.tools/node_modules/.bin/wrangler" "$@"

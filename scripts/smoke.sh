#!/usr/bin/env bash
set -euo pipefail

API_BASE="${API_BASE:-http://localhost:8000}"

curl -fsS "$API_BASE/api/health" | jq .

curl -fsS "$API_BASE/api/templates" | jq '.[0:5]'

curl -fsS -X POST "$API_BASE/api/tasks" \
  -H "Content-Type: application/json" \
  -d '{"title":"smoke","goal":"请输出一个最小总结"}' | jq .

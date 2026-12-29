#!/usr/bin/env bash
# Generates the two servers with the swagger binary given as $1. The configure files are hand-written and stay.
set -euo pipefail
cd "$(dirname "$0")"
export GOWORK=off
for target in today proto; do
  mkdir -p "$target"
  "$1" generate server -q -A tenants -P models.Principal -f spec.yaml -t "$target"
done
go get github.com/go-openapi/runtime@4dfaa3619a4645d7181ed9ef377ffe5c5b545de6
go mod tidy

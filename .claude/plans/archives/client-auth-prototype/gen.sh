#!/usr/bin/env bash
# Generates the client with the swagger binary given as $1. client/tenants_auth.go is hand-written and stays.
set -euo pipefail
cd "$(dirname "$0")"
export GOWORK=off
"$1" generate client -q -A tenants -f spec.yaml -t .
go get github.com/go-openapi/runtime@2f254923bf01
go mod tidy

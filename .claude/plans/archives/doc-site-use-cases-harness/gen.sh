#!/usr/bin/env bash
# gen.sh <bin-tag> <fragment.yaml> <suffix> [generate-model flags...]
#
# Wraps a definitions-only fragment in a minimal spec, runs `swagger-<bin-tag> generate model` from $BIN,
# adds the stub packages, builds, and prints "<name> OK | GENFAIL | BUILDFAIL".
# Output: $AUDIT/out-<bin-tag>/<fragment name><suffix>/ (gen.log, build.log, models/).
set -uo pipefail
H=$(cd "$(dirname "$0")" && pwd)
W=$(cd "$H/../../.." && pwd)
: "${AUDIT:?set AUDIT to a scratch dir}" "${BIN:?set BIN to a dir holding swagger-<tag> binaries}"
tag=$1 frag=$2 suf=$3; shift 3
name=$(basename "$frag" .yaml)$suf
out=$AUDIT/out-$tag/$name
rm -rf "$out"; mkdir -p "$out/custom"
{ printf 'swagger: "2.0"\ninfo:\n  title: doc example\n  version: "1.0"\npaths: {}\n'; cat "$frag"; } > "$out/swagger.yaml"
sed 's#^module .*#module example.com/doc#' "$W/go.mod" > "$out/go.mod"; cp "$W/go.sum" "$out/go.sum"
cp "$H"/stubs/custom/*.go "$H"/stubs/validation-custom/*.go "$out/custom/"; cp -r "$H"/stubs/pkgs/. "$out/"
case $name in *default-package*) mkdir -p "$out/models"; cp "$H/stubs/models_extra/my_tag.go" "$out/models/";; esac
if ! (cd "$out" && "$BIN/swagger-$tag" generate model -q -f swagger.yaml -t . "$@") >"$out/gen.log" 2>&1; then
  echo "$name GENFAIL"; exit 0
fi
if (cd "$out" && GOFLAGS=-mod=mod GOPROXY=off go build ./...) >"$out/build.log" 2>&1; then echo "$name OK"; else echo "$name BUILDFAIL"; fi

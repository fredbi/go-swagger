#!/bin/bash
# Sweep of 2026-12-11 for cli-polymorphism.md (D14, D20). Run it from the root of a go-swagger checkout.
# Needs mod/go.mod and mod/go.sum next to this script: a module "example.com/p", tidied after generating one cli, with the
# go-openapi versions of go-swagger's go.mod. Spec list with a discriminator:
#   grep -rlE '^\s*"?discriminator"?:' testdata hack/codegen-playground/presets --include=*.{yml,yaml,json}
# Results: OK, GENFAIL (generation), LIBFAIL (models or client), CLIFAIL (cli only).
# sweep.sh <binary> <outdir> <speclist>: per spec, generate cli, build models+client, then cli
BIN=$1; OUT=$2; L=$3; B=$(dirname $0); rm -rf "${OUT:?}"; mkdir -p $OUT; i=0
while read -r spec; do i=$((i+1)); d=$OUT/$(printf %03d $i); mkdir -p $d; cp $B/mod/go.mod $B/mod/go.sum $d/
 echo "$spec" > $d/SPEC
 if ! timeout 120 $BIN generate cli -q -f $spec -t $d > $d/gen.log 2>&1; then echo "GENFAIL $i $spec :: $(head -c 130 $d/gen.log | tr '\n' ' ')"; continue; fi
 (cd $d; export GOWORK=off GOFLAGS=-mod=mod GOPROXY=off
 if ! go build -gcflags=-e $(ls -d models client 2>/dev/null | sed "s|.*|./&/...|") > lib.log 2>&1; then echo "LIBFAIL $i $spec :: $(grep -v '^#' lib.log | head -1 | cut -c1-130)"
 elif ! go build -gcflags=-e ./cli/... > cli.log 2>&1; then echo "CLIFAIL $i $spec :: $(grep -vc '^#' cli.log) errors"
 else echo "OK $i $spec"; fi)
done < $L

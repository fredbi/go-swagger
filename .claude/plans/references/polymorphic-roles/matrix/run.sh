#!/bin/bash
# run.sh <swagger-bin> <outdir> [extra generate flags]: generates each matrix case into package cNN, builds, round-trips.
set -u
BIN=$1; OUT=$2; shift 2
M=$(cd "$(dirname "$0")" && pwd)
SPECS=$(mktemp -d -p $M)
names=$(python3 $M/make.py $SPECS)
mkdir -p $OUT; printf 'module x\ngo 1.24\n' > $OUT/go.mod
i=0
for n in $names; do
  i=$((i+1)); p=$(printf c%02d $i)
  echo "$p $n" >> $OUT/index.txt
  $BIN generate model -q --skip-validation "$@" -f $SPECS/$n/spec.json -t $OUT -m $p > $OUT/$p.gen.log 2>&1
  owner=$(python3 -c "import json;print(json.load(open('$SPECS/$n/case.json'))['owner'])")
  payload=$(python3 -c "import json;print(json.dumps(json.load(open('$SPECS/$n/case.json'))['payload']))")
  cp $SPECS/$n/case.json $OUT/$p.case.json
  mkdir -p $OUT/cmd/$p
  if grep -q "^func Unmarshal${owner}(" $OUT/$p/*.go 2>/dev/null; then
    decode="v, err := $p.Unmarshal${owner}(bytes.NewBufferString(in), runtime.JSONConsumer())"
  else
    decode="v := new($p.${owner}); err := json.Unmarshal([]byte(in), v)"
  fi
  cat > $OUT/cmd/$p/main.go <<GO
package main

import (
	"bytes"
	"encoding/json"
	"fmt"

	"github.com/go-openapi/runtime"

	"x/$p"
)

var _ = bytes.NewBufferString
var _ = runtime.JSONConsumer

func main() {
	in := \`$payload\`
	$decode
	if err != nil {
		fmt.Println("DECODE-ERROR", err)
		return
	}
	out, err := json.Marshal(v)
	if err != nil {
		fmt.Println("ENCODE-ERROR", err)
		return
	}
	fmt.Println(string(out))
}
GO
done
cd $OUT && GOWORK=off go mod tidy >/dev/null 2>&1
for line in $(cut -d' ' -f1 index.txt); do
  n=$(grep "^$line " index.txt | cut -d' ' -f2)
  files=$(ls $line/*.go 2>/dev/null | wc -l)
  errs=$(GOWORK=off go build -gcflags=-e ./$line/ 2>&1 | grep -c '\.go:')
  if [ "$files" = 0 ]; then res="NOGEN"; elif [ "$errs" != 0 ]; then res="BUILD($errs)"; else res=$(GOWORK=off go run ./cmd/$line 2>&1 | tail -1); fi
  python3 - "$n" "$res" $line.case.json <<'PY'
import json,sys
n,res,case=sys.argv[1],sys.argv[2],sys.argv[3]
want=json.load(open(case))["payload"]
def leaves(x,p=""):
    if isinstance(x,dict):
        for k,v in x.items(): yield from leaves(v,p+"/"+k)
    elif isinstance(x,list):
        for i,v in enumerate(x): yield from leaves(v,p+"/"+str(i))
    else: yield (p,x)
verdict=res
if not (res.startswith("BUILD") or res=="NOGEN" or "ERROR" in res):
    try:
        got=json.loads(res)
        if isinstance(want,dict) and "kind" in want and isinstance(got,dict) and "kind" not in got and want["kind"]: pass
        missing=[p for p,v in leaves(want) if (p,v) not in set(leaves(got))]
        verdict="OK" if not missing else "LOSSY "+",".join(missing)[:90]
    except Exception as e:
        verdict="BADJSON "+res[:80]
print(f"{n:18} {verdict[:110]}")
PY
done

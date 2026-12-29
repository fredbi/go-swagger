> [!NOTE]
> Last revision: 2026-11-19

# CLI parameter-name and newline-in-name injection

## Summary

A security advisory (reported against v0.36.7) shows a backtick in a body parameter name breaking out of the raw-string
usage text in `cli/registerflag.gotmpl` (`modelparamstringregistrator`). Triage found three more sinks of the same kind:

- a newline in a spec name ends the `//` comment that prints it (about 60 template lines, client + server + cli);
- a `"` in a discriminator name breaks the `"invalid <name> value: %q"` literal in the serializers;
- a `"` in an operationId breaks the client response `Error()`/`String()` messages and the API error messages.

Fix: escape at each site (option 2.b). Detection of dubious names moves to go-openapi/validate as a warning (option 2.a).

## Context

- Reporter's PoC spec, exactly as posted, does not build on v0.36.7 or master: an inline `{type: object}` body makes the
  CLI call `registerModelAnyFlags`, which is never defined. The vulnerability is still real with a `$ref` body.
- Newline payload legal at package and function scope: `x\nvar _ = func() int { println("X"); return 0 }()\n//`.
  `swagger validate` accepts such a spec. YAML cannot carry `\n` in a map key, so the fixture is JSON.
- `humanize`, `pascalize`, `camelize` drop newlines; `.ID`, `.MultipartFormName`, the app name and the serializer
  `.Name` are mangled; `x-go-type` is checked against Go identifier rules. Those sites are left as is.
- Previous rounds: [harden-generated-code-untrusted-spec.md](harden-generated-code-untrusted-spec.md).

## Trajectory

1. ✅ Point fix for the advisory (`escapeBackticks .Name`, `registerflag.gotmpl:87`)
2. ✅ Comment sites: raw `.Name`, `.DiscriminatorField`, `.Enum`, `.CollectionFormat`, `.SwaggerFormat`, `.Source`,
   `.Location` after `//` go through `escapeDoubleQuoted` (58 lines, 15 templates)
3. ✅ Double-quoted literal sites: discriminator (serializers) and operationId (client messages)
4. ✅ Harness [🏁]
5. 📝 Commit, advisory, release
6. 📝 Follow-ups outside this change

## Actions

1. ⏳ Branch `vuln-reports-round-4` (pushed), split in two commits:
   - ✅ `a7ad32f7b` CLI json flag usage (`registerflag.gotmpl:87`) — the only commit for the reporter's GHSA
   - ✅ `5353ebe15` comments + message literals — ours, no advisory
   - 📝 private fork PR for the GHSA
2. 📝 Advisory text: credit the reporter for the `registerflag` sink only
3. ✅ go-openapi/validate: warn on `\n`/`\r` in spec names, warning only (`b067f0b` on `feat/warn-on-dubious-names`,
   pushed). Other control characters, U+2028/2029: not in scope yet
   - 📝 bump go-openapi/validate in go-swagger once released
4. 🔍 CLI: inline `{type: object}` body calls the undefined `registerModelAnyFlags` (exists on v0.36.7, not security)
5. 🔍 `bitbucket.json`: generation is nondeterministic for `/values` vs `/values/` (same operation name, order flips)

## Achievements

1. ✅ Point fix ⭐⭐ — reporter's canary no longer prints; payload stays inside the raw string
2. ✅ Comment sites ⭐⭐ — 14 live sinks in the probe (client + cli) closed; server parameter sites also reachable
3. ✅ Literal sites ⭐⭐ — found while building the newline fixture, not reported
4. ✅ Harness ⭐⭐
   - `cli-injection.yaml`: body parameter with a backtick name
   - `names-injection.yaml`: operationId with a `"` payload and 200/404/default responses
   - `newline-name-injection.json` + 3 subtests (client, server, cli)
   - non-vacuous: reverting only the templates turns all new subtests red; with only the serializer fix kept, the
     three newline subtests stay red
   - regen diff over the 46 `testdata/codegen` specs × server/client/cli: byte-identical apart from `bitbucket.json`
     (pre-existing nondeterminism); same 5 generation failures on master
   - `go test ./...` green, `golangci-lint run --new-from-rev master`: 0 issues

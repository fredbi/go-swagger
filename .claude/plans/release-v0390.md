> [!NOTE]
> Last revision: 2026-12-22 — work starts on branch `release-v039` (worktree, dependencies updated by Fred); first topic:
> the diagnostics of go-openapi/analysis. 2026-12-20 — added defect D26 with #1450.
> 2026-12-15 — plan opened with its first candidate, the renderer on `genapp`. Issue candidates come from the
> triage of 2026-12-13.

# Release v0.39.0

## Summary

v0.39.0 follows v0.38.0. Work starts after the New Year; the size of the release stays open until then.

First candidate: go-swagger renders, formats and writes files through `github.com/go-openapi/codegen/genapp` instead of its own
`renderer`. The study found five gaps in `genapp` and four changes users will see: too much for the v0.38.0 release week
(Fred, 2026-12-15). `genapp` gets reworked first, then go-swagger switches.

The issues come from the triage: 20 candidates, not a commitment, reviewed in January 2027.

## Context

| Plan | Holds |
|---|---|
| [genapp-renderer.md](genapp-renderer.md) | the gap list: G1–G7, differences to check, B1–B4, `go mod tidy` |
| [issue-triage-v2.md](issue-triage-v2.md), section 3 | the 20 issue candidates for v0.39.0 |
| [release-v0380.md](release-v0380.md), "After v0.38.0" | follow-ups of v0.38.0: auth checkers, examples, registry cleanup |
| [name-collisions.md](name-collisions.md) | #1098 (test) and #1857 (fields against generated methods): probe and open questions |
| [go-swagger-defects.md](go-swagger-defects.md) | D26, planned here; parked defects (D14, D19, D20, D22, D25, D27) |

* Rule for v0.39.0 issues (triage): no change of generated code unless the spec or a flag asks for it, or the code does not compile
  or is wrong today.
* Fred's decisions (2026-12-15): the renderer switch targets v0.39.0. `go mod tidy` is a separate flag: `--init-module` does not
  imply it.

## Trajectory

0. ✅ Diagnostics of go-openapi/analysis in `generate`, `flatten`, `mixin` and `diff` (Fred, 2026-12-22)
1. 📝 Renderer on `genapp` [🛠️]
   > Challenge `genapp` with a real user. Fix `genapp`, do not work around it in go-swagger.

   1. 📝 `genapp` changes in codegen (G1–G6), then tag codegen and bump go-swagger
   2. 📝 `--tidy` on `genapp.TidyModule`
   3. 📝 Switch the renderer; `genapp.PackagePath` replaces `language.BaseImport`
   4. 📝 Regen-diff and migration guide
2. ✅ `type: object` rendered as `any` (#1450), with defect D26 (2026-12-22, uncommitted)
3. 📝 Issues from the triage, reviewed in January 2027
4. 📝 Follow-ups of v0.38.0, as Fred picks them

## Actions

### 0. Diagnostics of go-openapi/analysis

> analysis v1.0.4 added diagnostics (code, severity, JSON pointer) to `Flatten` (`FlattenOpts.OnDiagnostic`), `MixinWithOptions`
> (`WithMixinDiagnostics`, `WithMixinNames`) and `diff.SpecDifferences.Diagnostics()`. `release-v039` has v1.0.5: same API.
> A trial exists, branch `trial/analysis-diagnostics` (2026-12-14, built on an analysis pseudo-version and the v0.38.0 work):
> `388cba5e0` (flatten, generate) and `9ce34436b` (mixin, diff).

1. ✅ Port the two trial commits onto `release-v039` (2026-12-22): `8061462d7` flatten and generate, `1dfe855c5` mixin, diff
   and `serve --flatten`. Messages rewritten from the final diffs; backup `backup/release-v039-before-diag-rewrite`
2. ✅ `serve --flatten` logs the flatten diagnostics (Fred, 2026-12-22): `Execute` builds the callback once, before the context
   (contextcheck); logs at startup and on each reload
3. ✅ Docs [📚]: `migrate/v0.38/` left as released; new `migrate/v0.39/`; usage pages regenerated; Hugo builds with Relearn
   9.6.0. Hugo warns on `#diagnostics` links into included pages, but the anchors exist
4. ✅ Tests (2026-12-22): all pass, lint 0 issues; regen-diff on 4 specs, base vs new: no diff. The trial's tests
   (`cmd/swagger/commands/diagnostics_test.go`, `generator/diagnostics_test.go`, fixture
   `testdata/enhancements/flatten-conflicts/`), plus a regen-diff of `hack/codegen-testdata.yaml`: generated code must not change

### 1. Renderer on genapp

> Details and proposals for each gap: [genapp-renderer.md](genapp-renderer.md).

1. 📝 **codegen: `genapp` changes**, one PR each in `go-openapi/codegen`
   1. ⚠️ G1 Verify mode: a way to get the bytes `RenderFile` would write, without touching the disk (`swagger verify`)
   2. ⚠️ G2 Format choice per template: the skip function sees the template, not only the target
   3. ⚠️ G3 File modes: `0o644` / `0o755` through the umask, no `Chmod`; `WithFileMode` / `WithDirMode`
   4. 📝 G4 Package functions `EnclosingModule(dir)` and `PackagePath(dir)`
   5. 📝 G5 Skip a `go.mod` that cannot be read (`EBADF` under WASI); check `os.Root` on `wasip1` with the playground
   6. ♥️ G6 Doc: `goPath()` reads the environment, `doc.go` says no function but `TidyModule` does
   7. ♥️ G7 Write-once files (`SkipExists`) inside the root. Optional: go-swagger can keep its `Stat`
   8. 📝 Tag codegen, then one bump commit in go-swagger. Never push a go.mod with a local `replace`
2. 📝 **`--tidy`** on the generate commands, on `genapp.TidyModule`. Independent of the switch, but stays in v0.39.0 with
   the rest (Fred, 2026-12-15)
   * Opt-in, never implied by `--init-module` (Fred, 2026-12-15)
   * Runs in the module directory; `GOWORK=off` for a module made by `--init-module`, the user's workspace otherwise
   * Skipped with `--dump-data`, `verify` and seeded options. Prints `cmd.imports` only without `--tidy`
3. 📝 **Switch the renderer**: `renderer.writeTo` calls `GoGenApp.RenderFile`; `location()` stays in go-swagger
   * Formatter options passed through `WithFormatOptions`; `ImportSet` makes the `cmd.imports` notice exact
   * B1: decide what happens to a custom layout writing outside `--target` (refuse, or `WithRoot`).
     `generate markdown --output` gets its own `GoGenApp`
4. 📝 **Regen-diff** against a baseline binary over `hack/codegen-testdata.yaml` and the examples: zero diff, except B1–B4.
   Settles the three `BaseImport` / `PackagePath` differences
5. 📝 **Migration guide** [📚]: B1 writes under the target, B2 symbolic links, B3 `.unformatted`, B4 temporary files

### 2. Objects rendered as an interface: #1450 and D26

> Both are about a schema that should be an object and becomes an interface. They ship together (Fred, 2026-12-20).

1. ✅ **#1450**: `--with-object-as-map` and `x-go-map` (true/false). The type resolver and the model builder
   both use `impliedAdditionalProperties` (`generator/object_map.go`): `additionalProperties: {}` is implied on their view of
   the schema, the spec is not changed (the served `swagger.json` stays as written; a spec pass was tried and dropped for
   this reason). Also covers `minProperties`/`maxProperties` objects without properties (same output, fixes their `allOf`
   member). Default unchanged
2. ✅ **D26**: a subtype becomes an interface when its other `allOf` member has no type. The code does not compile today, so the
   fix needs no flag. Cause, repro and likely fix: [go-swagger-defects.md](go-swagger-defects.md)
3. ✅ Tests [🏁]: fixture `testdata/bugs/1450`, server any/map + client map, test programs; D28 found. Build the models of 2161, and of the reduced specs of D26, with and without the #1450 flag

### 3. Issues from the triage

Candidates in [issue-triage-v2.md](issue-triage-v2.md), section 3: 4 that do not compile or give wrong JSON, 9 small ones, 7 larger
or behind a flag. Review in January 2027, then copy the chosen ones here.

### 4. Follow-ups of v0.38.0

Listed in [release-v0380.md](release-v0380.md), "After v0.38.0": more `--with-auth` checkers in runtime, the OAuth2 login example, the registry cleanup with `regctl`. Copy here what Fred picks.

## Achievements

_None yet._

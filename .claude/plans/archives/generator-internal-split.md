> [!NOTE]
> Last revision: 2026-12-06 (done, merged as #3552; remaining later candidates parked)

# Move the model-free parts of package generator to internal packages

## Summary

Package `generator` holds 25 source files, 44,883 lines with tests. Much of it never touches the data model of
`structs.go` (`GenSchema`, `GenOperation`, ...) or `GenOpts`: spec loading, Go identifier checks, package aliasing,
small helpers. Move those to internal packages with their tests, so `generator` keeps the model and what builds it.

The move changes no generated output: regeneration must stay byte-identical to master in both naming modes.

## Context

A probe (`go/packages`, scratchpad `deps/`) marks a top-level declaration as bound when it references, directly or through
what it calls, a type of `structs.go` or `options.go`. About 2,400 lines come out free. The probe misses that the `Gen*`
types embed `resolvedType`, so `resolvedType` and `typeResolver` (types.go, ~920 lines) are free only on paper: they stay.

The files in scope:

| File | Lines | Free | Notes |
|---|---|---|---|
| `spec.go` | 338 | all but `specAnalyzer` glue | `specAnalyzer` embeds `*GenOpts` and writes back `Spec` and three `FlattenOpts` fields |
| `name.go` | 65 | all | needs `xGoName`; calls `naming.PrefixForName` |
| `sanitize.go` | 94 | all | needs `xGoName`, `xGoType`; `validateGoTypeExtension` is dead (only its test calls it) |
| `principal.go` | 43 | all | needs `iface`, `importAlias`, `deconflictPrincipal` (operation_helpers.go) |
| `shared.go` | 498 | ~140 | see below |

`shared.go`, free parts: `pruneEmpty`, `concatUnique`, `trimBOM`, `fileExists`, `dumpData`, `importAlias`,
`ensureDedupedImports`, `gatherModels`, `securityRequirements`, `getExtraSchemes`, `gatherURISchemes`,
`titleOrDefault`/`appNameOrDefault`/`mainNameOrDefault`. Bound, they stay: `TemplateOpts` (exported, a `GenOpts` field),
`GenOpts` methods, `gatherOperations` (takes `*GenOpts`), `gatherSecuritySchemes`, `gatherExtraSchemas`.

Public API: `generator.WithAutoXOrder` is called by `cmd/swagger/commands/mixin.go`; `generator.BytesToYAMLv2Doc` has no
caller. `cmd/` cannot import `generator/internal/...`.

Shared dependency: the `x-*` extension names (`xGoName`, `xGoType`, `xOrder`, `xSchemes`, ...) live in `types.go` and are
used across 10 files. Two of the new packages need some of them.

## Trajectory

1. ✅ Leaf package for the vendor extension names
   * `generator/internal/extensions` (name to settle): the `x-*` constants, exported (`extensions.GoName`, ...).
   * `generator` uses them in place of `xGoName` & co.
2. ✅ `generator/internal/goident`: Go identifiers from spec names
   * From `name.go`: `exportGoName`, `schemaGoName`, `extensionGoName`, `extensionGoNameOrError`.
   * From `sanitize.go`: `isGoIdentifier`, `isGoQualifiedType`, `validateGoIdentifierExtension`,
     `sanitizeGoNameOverride`. Drop `validateGoTypeExtension` (dead).
   * Tests: `name_test.go` (6 tests), `sanitize_test.go` minus `TestPrintTagsCustomTagContained` (model printing, stays).
3. ✅ `generator/internal/pkgnames`: package names and import aliases
   * `principal.go` (`resolvePrincipal`, `principalAlias`, `principalIsNullable`), `importAlias`,
     `ensureDedupedImports`, and from `operation_helpers.go` the `deconflict*` and `rename*Package` helpers.
   * Tests: `TestResolvePrincipal`; the deconflict tests in `operation_helpers_test.go`, if any are model-free.
4. ✅ `generator/internal/specs`: load, validate, flatten and query a spec
   * The analyzer of `spec.go` takes an options struct (spec path, flatten options, validate, definitions-only,
     properties order, rooted, restricted) and returns the document, the analysis, the final spec path and the flatten
     options it used. `generator` keeps a thin `analyzeSpec(opts *GenOpts)` that copies those back into `GenOpts`.
   * `WithAutoXOrder` (`generator` keeps an exported wrapper), `applyDefaultSwagger`. Drop `BytesToYAMLv2Doc`.
   * From `shared.go`: `gatherModels`, `securityRequirements`, `getExtraSchemes`, `gatherURISchemes`.
   * Tests: `spec_test.go`, `spec_security_test.go`, `TestShared_GatherModel`, `TestShared_Issue2113`,
     `TestShared_Issue2743` (they call `validateAndFlattenSpec`), built on the options struct instead of `testGenOpts`.
5. ✅ Small helpers left in `shared.go`
   * `pruneEmpty`, `concatUnique`: replace with `slices` calls where the order of the result does not matter, else move.
   * `trimBOM`, `fileExists`, `dumpData`, `*NameOrDefault`: decide per function (keep, move, or inline).
6. ✅ 🏁 Verification, per step
   * `go test ./...`, lint, regen byte-identical to master in both naming modes (12-spec set + nested specs).
   * Exported API of `generator` unchanged, or changed only as decided below.

## Later candidates (parked)

Found by the probe, model-free, bigger or riskier:

* `formats.go` (205 free lines): zero values, string converters and formatters, format mappings.
* ✅ `media.go` (75): moved to `generator/internal/mediatypes` (`10eb3d2a4`); `makeSerializers` stays (builds `GenSerializer`).
* `support.go` (57): `trimInfo`, `trimTags`, `trimExternalDoc`, `generateReadableSpec` (spec rewriting, fits `specs`).
* `model.go` (57): `hasValidations`, `hasFormatValidation`, `hasContextValidations` (read `spec.Schema` only).
* `operation_helpers.go` (158): `sortedResponses`, `intersectTags`, `hasStreamingFormEnabled`, `producesOrDefault`.

## Actions

1. ✅ Settle the decisions below.
2. ✅ New worktree and branch from master; one commit per trajectory step (1 to 5).
3. ✅ Run the verification after each step.

## Decisions to settle

1. ✅ Package names: `extensions`, `goident`, `pkgnames`, `specs`.
2. ✅ `WithAutoXOrder`: keep an exported wrapper in `generator`. A full rewrite of the function is planned later.
3. ✅ `BytesToYAMLv2Doc`: drop it.
4. ✅ `validateGoTypeExtension`: drop it; a malformed `x-go-type` keeps its warn-and-skip in `hasExternalType`.
   It never had a caller: `c310b7a44` added it unwired, `e421af14d` only dropped its constant `extension` parameter
   (`unparam`).

## Achievements

1. ✅ Probe of free declarations per file, with their users.
2. ✅ Branch `refact/generator-internal-split` (worktree `.worktrees/generator-split`), 5 commits ⭐⭐
   * `generator`: 70 → 63 files, 44,883 → 43,584 lines with tests.
   * `extensions`: exported `x-*` constants.
   * `goident`: `ExportName`, `SchemaName`, `ExtensionName[OrError]`, `IsIdentifier`, `IsQualifiedType`,
     `SanitizeNameOverride`; `validateGoTypeExtension` dropped.
   * `pkgnames`: `Deconflict`, `DeconflictTag`, `Rename{Operation,Server,API,Implementation}`, `ImportAlias`,
     `EnsureDedupedImports`, `ResolvePrincipal`, `PrincipalAlias`, `PrincipalIsNullable`.
   * `specs`: `Analyzer` built from `Options` (shares `FlattenOpts`; `generator.analyzeSpec` copies `SpecPath()` back
     to `GenOpts.Spec`), `WithAutoXOrder` (exported wrapper kept in `generator`), `GatherModels`, `URISchemes`,
     `ExtraSchemes`, `SecurityRequirements`. `BytesToYAMLv2Doc` unexported.
   * Step 5: only `concatUnique` replaced (both callers sorted its result). Kept: `pruneEmpty` (order-preserving, 5
     callers), `trimBOM`, `fileExists`, `dumpData`, `*NameOrDefault`.
   * Verified per step: `go test ./...`, golangci-lint 0 issues, regen byte-identical to master in both naming modes
     (12-spec corpus + nested specs); extra checks for `--keep-spec-order`/`--accept-definitions-only` and 5
     multi-scheme specs.
   * Noticed: `--keep-spec-order` on a split spec (`testdata/bugs/2216/swagger.yml`) fails on master too: the temporary
     x-order copy breaks relative `$ref`s. Relevant to the planned `WithAutoXOrder` rewrite.

> [!NOTE]
> **Archived 2026-12-13** — done, released in v0.37.0 (#3550, #3551). Left: the polishing items, now in the parked list of the release plan.
> Last revision: 2026-12-05 (go-swagger `db49ee2e5` on codegen v0.0.7, nested item naming reworked)

# Mangle names and build funcmaps with go-openapi/codegen

## Summary

go-swagger names things with `swag/mangling.NameMangler` and builds its template functions in
`generator/internal/funcmaps`, on top of sprig. Switch both to `codegen/mangling.GoMangler` and
`codegen/funcmaps/golang.FuncMap` by default, and keep a legacy option that restores today's names and sprig for users
who cannot take the renames. Then trim the go-swagger copies of the functions codegen now owns.

Worktree: `.worktrees/refact/mangling`, branch `feat/codegen-mangling`, from master `7c4af3355`.
codegen round 2 shipped in v0.0.7; go-swagger requires codegen, codegen/mangling and gofumpt at v0.0.7.

## Context

Today (master):

- One mangler instance: `language.Options.Mangler` (a `swag/mangling.NameMangler` value), built in `Options.Init`
  with `PrefixForName` and the extra initialisms.
- Funcmap: `funcmaps.DefaultFuncMap(lang)` = `golangfuncs.FuncMap(mangler)` (go-swagger functions coalesced over
  `sprig.TxtFuncMap()`) + entries bound to `LanguageOpts`. `cliFuncMap` and `markdownFuncMap` add scope-specific
  entries.
- `pascalize` is `ToGoName(ToGoName(x))`, with `PrefixForName` for one-symbol names ("+" → "Plus").

### Probe: shipped templates

- Sprig: only `upper` (10 calls) and `split` (8 calls, all `serializers/sub-type.gotmpl`).
- go-swagger functions missing from codegen, used: `arrayInitializer`, `cleanupEnumVariant`, `containsPkgStr`,
  `dropPackage`, `fold`, `hasInsecure`, `hasSecure`, `httpStatus`, `imports`, `mdBlock`, `mediaGoName`,
  `padSurround`, `toPackageName`, `toPackagePath`, `varname`.

### Probe: the two manglers on 13,579 names from `testdata` specs

`ToGoName` vs `IdentExported`: 1982 names change (14.6%). By kind: ALL CAPS 986, caps run not an initialism 411,
symbols 401, letter after digit 70, leading digit 64, plural initialism 45.

### Regeneration, new default against master (round 2)

12 specs × server/client/cli, stratoscale ×2, markdown ×2.

- Round 2 recount: 462 files change in place, 361 move (round 1: 458 / 361). No new rename class shows up in this
  spec set; the round 2 effects (trailing symbols, `+1`, nested index variables, `typeVar`) are pinned by tests.
- Odd but rule-conform: a caps run glued to a lower-case word splits before its last capital, as Go camel case
  does: `DeprecatedPATCHahuman…` → `DeprecatedPatcHahuman…` (cropwise spec, 22 names; same in round 1). The moves: legacy split all-caps words letter by letter (`get_j_w_k_operation.go`,
  `deprecated_g_o_n_e_…`), and the tag packages (`nr123abc` → `one_hundred_and_twenty_three_abc`,
  `hash_tag_donuts` → `hash_donuts`).
- 699 distinct identifier renames. Top classes: initialisms now applied in camel names (`Id` → `ID`,
  `xHttpRequestId` → `xHTTPRequestID`, `ids` → `IDs`), all-caps words that are not initialisms (`RM` → `Rm`,
  `GONE` → `Gone`, `JWK` → `Jwk`), tag packages and their handlers (`Nr123abcTestIDHandler` →
  `OneHundredAndTwentyThreeAbcTestIDHandler`).
- Every output builds, except 5 that fail on master too, with the same errors (CLI on discriminators, 2111,
  swagger-codegen-tests, existing-model).
- Legacy (`--legacy-naming --with-sprig`): byte-identical to master over 1,791 files.
- Raw list: `scratchpad/mangle/renames.txt`.

## Trajectory

1. ✅ codegen fixes, round 1 (merged: `CIDR`, dash runs, `Humanize`/`Sentence`, `FileStem`, `upper`/`split`/`sentence`)
2. ✅ codegen fixes, round 2 (released in v0.0.7)
   * ✅ `WithInnerSymbolsAsSeparators(bool)`: a symbol, operator or named symbol rune with letters or digits on both
     sides separates words; at either end it is spelled out (`get /pets` → `GetPets`, `rate%` → `RatePercent`,
     `pets/` → `PetsSlash`). Off by default; go-swagger turns it on. Fixes the `rate`/`rate%` enum collision.
   * ✅ Lower-case letters after a digit stay with the number: `k8s` → `K8s`, `av2on`, `2nd`. An upper-case letter
     still starts a word (`2FA`, `v2Beta`). Digits are `Nd` only; `No`/`Nl` numerals (`½`, `²`) stay symbols.
   * ✅ A number glues to the token before it only when nothing stood between them in the input: `v4`, `k8s` glue;
     `simple 1` → `simple_1`, `repro #1897` → `repro-1897`. Identifiers are unchanged (no separator).
   * ✅ `GoMangler.PackageStem`: snake case, leading number spelled out, a suffix appended to keywords, builtin
     functions, `main`/`internal`/`vendor`/`testdata` and Windows device names; `v2` → `version2`.
   * ✅ `WithGoPackageRepairSuffix` (default `pkg`); go-swagger sets `_swagger`.
   * ✅ `OK` in codegen's default initialisms.
   * ✅ Caps runs split into known initialisms (`IDOK` → `ID`+`OK`, `XMLHTTP`); new `Tokens.Split`.
   * ✅ An apostrophe between two letters is dropped: `field's` → `fields`.
   * ✅ Tests, 20s fuzz on `FuzzGoIdent`, lint clean, docs (`design.md`, `v1-differences.md`).
   * ✅ Released as v0.0.7; its sources match the tested worktree.
3. ✅ A mangler interface: `generator/internal/naming.Mangler`, legacy and codegen adapters
   * `ExportedName` (the `pascalize` form), `PackageName` (tag packages: `PackageStem` / legacy prefix +
     `ToFileName`), `naming.GoMangler(m)` hands the configured `GoMangler` to the codegen funcmap.
   * codegen adapter: `WithInnerSymbolsAsSeparators(true)`, `WithGoPackageRepairSuffix("_swagger")`, extra initialism
     `AO` (`AO0`, `AO1`).
4. ✅ Funcmap built on `codegen/funcmaps/golang`, go-swagger functions merged on top, sprig coalesced underneath when on.
   Copies of codegen functions removed (`json`, `dict`, `gt0`, `isInteger`, the comment helpers, ...).
5. ✅ Switches: `--legacy-naming`, `--with-sprig`; config `naming: {legacy: true}`, `templates: {sprig: true}`; a
   `readConfig` step in `Prepare`. Names confirmed.
   * `shared.go`: unnamed operations trim the path's leading `/` before `TitleName` (legacy unchanged).
6. 🏁 Tests
   * ✅ Dedicated tests share cases and run both manglers side by side: `naming.TestManglers` (every method),
     `language.TestGolang_ManglePackage` / `TestGolang_MangleFileName`.
   * ✅ `TestFuncMap`: `gt0` now comes from codegen (`func(any) bool`); comment helper tests go through the funcmap.
   * ✅ All 34 generator tests updated to the new mangler (subagent + template fixes); `./generator/...` and `./cmd/...` green.
7. ✅ codegen v0.0.7: replace commit dropped, bump folded into the feature commit (now `db49ee2e5`); build, tests, lint clean.
8. ✅ 📚 Docs: `docs/generate/naming.md` (switches, rename classes), flag lists, sprig note in `template_layout.md`.

## Actions

1. 📝 go-swagger: push `feat/codegen-mangling`, open the PR.
2. ♥️ Polishing: variadic `camelize .Name "Field"`; codegen idempotence on `IDI`-like runs.

## Open points

1. 🔍 Unstable leftovers: `C C P` → `CCP` → `Ccp`; `utf-8` → `Utf8` → `UTF8`.
2. ✅ `CamelName` repairs keywords (`type` → `typeVar`): accepted. Root cause parked: templates write
   `{{ camelize .Name }}Field`, keeping the suffix outside the argument.
   * ♥️ Final polishing: let `camelize` (and kin) take several args and join them with a space, so templates write
     `camelize .Name "Field"` → `Camel(strings.Join(args, " "))`. Touches many templates.
3. ✅ Nested index variables: the generator re-mangled `prev.ValueExpression + "I"`, and templates rebuilt names by
   concatenation and ran `varname` again on `ValueExpression`. Both assumed `VarName` leaves a trailing `I` alone and is
   stable on its own output; codegen is neither (`xII` → `xIi`, `workspaceIDI` → `workspaceIdi`).
   * Fix (folded into `db49ee2e5`, replaces `stableVarName` and the template rewrites): `itemVarName` mangles the spec name once and
     appends `I`; deeper levels append `I` without mangling; the 4 templates drop `varname` around `ValueExpression`
     (91 calls on 66 lines). Nested names keep master's spelling (`siNestedIIR`, `workspaceIDI`).
   * Legacy byte-identical: 12-spec set and nested specs (856 files). New default: nested specs all build; 12-spec set
     9 OK, 5 known failures with master's error counts. Test churn 2,500 → 1,290 lines (`parameter_test.go` 1,076 → 28).
   * 🔍 Underneath, still open for codegen: `IdentUnexported` is not idempotent on `IDI`-like runs. go-swagger no
     longer depends on it.
4. ✅ `+1` → `PlusOne`: `numbers.NumberWords` spells an explicit `+` ("plus one"), so `IdentExported` and `ConstName`
   agree. 🔍 Left as is: `Snakize`/`FileStem` drop a leading `-` (`-1` → `1`, same as `1`).
5. ✅ Extra initialisms: go-swagger upper-cases them (`xy` → `XY`) in `naming.New`/`NewGoMangler`; `Initialisms()` uses
   the same list. codegen keeps an initialism as spelled (mixed case like `IPv4`), by decision.
6. ✅ `_test` file stems get `_swagger` through `FileName` (`search_opgroup_test_swagger.gol`): confirmed.

## Decisions

1. ✅ New mangler by default.
2. ✅ The mangler switch gets a CLI flag and a config key.
3. ✅ Two switches: mangler choice, and sprig on/off (off by default, `funcmaps.Coalesce` underneath).
4. ✅ `Humanize` lower-case; `Sentence` capitalizes.
5. ✅ Inner symbols: an option in codegen, used by go-swagger.
6. ✅ `PackageStem` with its own repairs for directories.
7. ✅ Letters after a digit stay with the number.
8. ✅ Symbols at either end are spelled out, even with the inner-symbols option.
9. ✅ `OK` joins codegen's default initialisms.
10. ✅ Package repair suffix is a codegen option; go-swagger uses `_swagger`.
11. ✅ A number glues only to the token right before it in the input.
12. ✅ Only the dedicated tests check both manglers; generator tests use the new one.

## Achievements

1. ✅ Probes: template function survey; mangler comparison on 13,579 names. ⭐⭐
2. ✅ Legacy adapter byte-identical to master; new default builds wherever master builds. ⭐⭐

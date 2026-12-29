> [!NOTE]
> Last revision: 2026-12-04 (done, merged)

# Format generated code with go-openapi/codegen/formatting

## Summary

go-swagger formats what it renders with `golang.org/x/tools/imports.Process` (default), or with `language.FormatLite`
(`--with-custom-formatter`), which fixes imports itself and then calls `imports.Process` anyway. Replace both with
`formatting.Format` from `go-openapi/codegen` v0.0.5, and add a `gofumpt` option read from the config file only.

Worktree: `.worktrees/refact/formatting`, branch `feat/codegen-formatting`, from master `da5159ae3`.

## Context

Today (master):

- `renderer.format` calls `LanguageOpts.FormatContent` with `WithFormatOnly` and `WithFormatLocalPrefixes(baseImport)`.
- Default: `defaultGoFormatFunc` sets the global `imports.LocalPrefix` under `importsMx`, then `imports.Process` with
  `TabWidth: 2`, `Fragment: true`. Unless `FormatOnly`, goimports also **adds** missing imports by searching the module
  cache.
- `--with-custom-formatter`: `FormatLite` parses (or wraps a fragment), drops unused imports by guessed name, adds a
  few by name from `autoImports`, prints, then `imports.Process` with `FormatOnly: true`.
- `x/tools` is used only by `generator/internal/language` (`options.go`, `golang.go`, `format_lite.go`).
- The config file is read by viper into `LanguageDefinition{Layout}` in `prepare.go:203`. It has no other key yet.

`codegen/formatting` v0.0.5:

- `Format(w, src, opts...) (*ImportsReport, error)`. Takes `[]byte` or `*bytes.Buffer`, handles fragments, sorts and
  groups imports in one pass (`WithImportGroups`), drops duplicate imports, rejects contradictory ones
  (`ErrInconsistentImports`).
- ❌ It **never adds** an import. A template that relies on goimports to add one breaks with "undefined: x".
- ❌ It only prunes an import whose name it knows: alias, stdlib table, `WithResolvedImports`, or
  `WithForceImportsPruning`. Templates write `strfmt`, `validate`, `swag/*`, `runtime/*` unconditionally and rely on
  pruning, so without one of those options an unused guessed import stays and the file fails with "imported and not used".
- Prints with tab width 8 (gofmt), fixed. Today's `imports.Process` uses 2. Under `UseSpaces|TabIndent` the width never
  reaches the output (`format.go:27`), so this changes nothing. No tab width option is needed unless the probe shows a diff.
- `WithGoFumpt()` needs a blank import of `codegen/formatting/enable/gofumpt`, a separate module (pulls
  `mvdan.cc/gofumpt`), tagged `formatting/enable/gofumpt/v0.0.5`.
- `gofumpt.Configure(WithLangVersion, WithModulePath, WithExtraRules)` sets process-wide settings.

## Trajectory

1. ✅ Probes (9 specs: server + client + cli each, baseline binary from master vs probe binary)
   * ✅ Guessed pruning only: 47 files keep an unused bare import; models import `client`, which gives import cycles. ⛔
   * ✅ `WithForceImportsPruning`: nothing in doubt. Missing imports only, all goimports used to add:
     header (model) `bytes context encoding/json io strconv`; client/response `context encoding/json fmt`;
     server/operation `context`; server/parameter `mime/multipart`; cli/cli `fmt strfmt`; cli/completion and
     cli/documentation `fmt os`; cli/operation `encoding/json swag/typeutils`. Written into the templates.
   * ✅ After that: no new build errors, no import missing, output gofmt-stable. Only import blocks differ from master
     (new grouping: stdlib, go-openapi, target module, others), plus bitbucket's own nondeterminism (duplicate ops).
   * ✅ Tab width: no effect, confirmed (no alignment diff anywhere).
   * ✅ Found: `go/printer` needs two passes on a doc comment ending in `//` `//` above an indented `type` line;
     `format.Source` does the same, goimports hid it by printing twice. Fixed in the templates: `schema.gotmpl` and
     `schemapolymorphic.gotmpl` write `type` at column 0.
   * ✅ Contrib `stratoscale` (5 specs, server + client): only `contrib/stratoscale/server/configureapi` missed
     `encoding/json`, now written. Then clean as above. Markdown writes no Go, so it needs no probe.
2. ✅ Formatter
   * ✅ `defaultGoFormatFunc` formats with `formatting.Format`: groups stdlib, `github.com/go-openapi`, base import,
     others; `WithForceImportsPruning`; `WithPackagesUnderSeveralNames` (codegen, unreleased).
   * ✅ Dropped `FormatLite`, `importsMx`, `imports.Options`, `WithFormatOnly`; `x/tools` now indirect.
   * ✅ Templates write every import they need (shared `importsStdlib` / `importsOpenapi` defines).
   * ⛔ Log `ImportsReport.PathsInDoubt()`: nothing is in doubt under forced pruning.
3. ✅ Config file only, no CLI flag. A `formatting:` key next to `layout:`:

   ```yaml
   formatting:
     gofumpt:
       enabled: true
       lang_version: go1.25   # optional; gofumpt default go1 holds back the newer rules
       extra_rules: [group_params]  # optional
   ```

   * ✅ `enable/gofumpt` imported by `language`; `ConfigureGoFumpt` with `lang_version`, `extra_rules`, called in
     `Prepare`. The module path is not passed (gofumpt only uses it to find the go version, which we set).
   * ⛔ Auto-detecting the language version from the target `go.mod`: not now, too fiddly.
4. ✅ CLI: `--with-custom-formatter` deprecated and ignored, like `--allow-template-override`.
5. ✅ 🏁 Tests: formatter unit tests, config tests (`TestPrepare_ConfigFormatting`), `TestAliasTagPackages`.
6. ✅ 📚 Docs: "Formatting generated code" in `template_layout.md`; flag marked deprecated in `docs/generate/*.md`;
   `requirements.md` note and the troubleshooting row in `usage/generate.md`.
7. ✅ Release: codegen v0.0.6 has `WithPackagesUnderSeveralNames` (branch `feat/import-under-several-names`, worktree
   `codegen/.worktrees/import-names`), then drop the local `replace` in go-swagger's `go.mod` and bump.

## Actions

1. ✅ Probe 1 (regen with `formatting.Format`, no gofumpt).
2. ✅ Template imports and `type` indentation (in the worktree, uncommitted).
1. ✅ codegen v0.0.6 released; `replace` dropped, go-swagger bumped (gofumpt enabler v0.0.6 too).
2. ✅ Committed and merged; examples regenerated: only import blank lines and ordering changed.
3. ♥️ Follow-up: `postModelsSection` existed for goimports only; `cliModelcli` could move to the models section.
4. ✅ Replace the probe switch with the real formatter, then 3–6.
4. ✅ Probe the stratoscale contrib set the same way.

## Findings during implementation

1. ❌ The probe missed imports the unit fixtures need (`server/responses` → `strfmt`; `server/operation` with
   `ExtraSchemas` → `json bytes io`). Fixed by two shared defines in `templates/imports.gotmpl`, `importsStdlib` and
   `importsOpenapi`, called by the 8 templates that render shared sub-templates (header, client/parameter,
   client/response, server/operation, server/parameter, server/responses, cli/modelcli, cli/operation). Forced pruning
   drops what a file does not use. Left out on purpose: stdlib `runtime`, `doc`, `flag`, `parser` (clash with
   third-party names); `server/urlbuilder`, `server/main`, `server/server` keep explicit lists (bare stdlib `errors`).
2. ✅ `TestBuilder_Issue1703`: the generator imports the tag package `…/restapi/jwk` bare *and* `jwk
   "github.com/user/package"` (x-go-type alias). goimports kept both (plus a duplicate `runtime`): master's output
   never compiled, the test only greps the alias. `Format` now fails: "the name jwk is bound to 2 packages".
   Fixed: `aliasTagPackages` (after the operation loop) renames a tag package whose alias an `x-go-type` import uses
   (`jwk` -> `jwkops`), on every operation of the tag. Probe: both import cycles of master's output are gone.
3. ✅ `external-types` example: the spec imports package `fred` bare in some definitions and as `alternate` in others,
   on purpose. Go accepts one package under two names; `Format` rejects it (`ErrInconsistentImports`).
   Fixed: new codegen option `WithPackagesUnderSeveralNames` lifts that check; one name, two packages still fails.
4. ✅ `import "io"` expectations (6 in moreschemavalidation fixtures): `Format` keeps the parentheses, as gofmt does.
5. ⚠️ Breaking for users with their own templates (`--template-dir`, contrib copies): a template that relied on
   goimports to add an import now fails to build with "undefined: x". Release note needed.

## Decisions

1. ✅ Formatting options come from the config file only.
2. ✅ `--with-custom-formatter` is deprecated now.
3. ✅ gofumpt language version is a config key of the gofumpt section; no auto-detection.
4. ⛔ Tab width: no option; the probe confirmed the width never reaches the output.
5. ✅ Tag package vs `x-go-type` alias: the tag package takes the alias.
6. ✅ One package under several names: allowed, by a new codegen option.

## Achievements

1. ✅ Formatter migrated; `go test ./...` passes; lint clean. ⭐⭐
2. ✅ Final probe (9 specs + 5 stratoscale, server/client/cli): build errors identical to master except 1703 (cycles
   gone), output gofmt-stable, bodies identical outside import blocks except the `jwkops` qualifier. ⭐⭐
3. ✅ codegen `WithPackagesUnderSeveralNames`, tested and checked by mutation. ⭐

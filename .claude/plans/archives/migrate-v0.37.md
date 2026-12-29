> [!NOTE]
> Last revision: 2026-12-07 (rev. 8, done: #3560, #3561, #3562, #3563, #3564; C.3 parked; archived)

# Migrate to v0.37.0: a doc-site section

## Summary

v0.37.0 changes the generated names, the template functions, the template repository and the formatter. Users who
regenerate with custom templates or a config file will hit build failures or renamed identifiers. We add a section
"Migrate to v0.37.0" to the doc site: one landing page with a checklist, and child pages for naming, options and
config, custom templates, and changes to generated code. It absorbs `docs/generate/naming.md` (draft, outside the
site). We also fix the pages that still describe v0.36 or announce v0.37 as "forthcoming".

## Context

Changes since v0.36.8 (2026-11-19) that a user can see, from the commit log:

| PR / commit | Change | Who is hit |
|---|---|---|
| #3550 | names from `codegen/mangling`; `--legacy-naming` / `naming.legacy` keeps v0.36 names | everyone who regenerates |
| #3550 | sprig off by default; `--with-sprig` / `templates.sprig` | custom templates using sprig |
| #3551 | funcs removed or moved: `toPackage`, `mediaTypeName`; codegen copies replace `gt0`, `dict`, `isInteger`, comment helpers | custom templates |
| #3545 | codegen templates-repo: templates renamed after their address (`serializers/basetypeserializer` -> `serializers/polymorphic`), `filepaths/` defines for target and file name, `{{ path . }}` -> `.ErrPath`, doc-type helpers -> `.DocType`, unknown template name fails the build | custom templates, config layouts |
| #3545 | config: `asset:` prefix dropped (`source: model`) | config files |
| #3543 | `--allow-template-override` deprecated, ignored: every template can be overridden | scripts |
| #3546 | goimports -> `codegen/formatting`: no import added; import grouping changes; `formatting.gofumpt` config; `--with-custom-formatter` ignored; tag package alias `<tag>ops` on clash | custom templates, diffs |
| #3541 | generated server no longer pins TLS curves (P-256) | servers relying on the pin |
| #3557 | enum values that do not decode rejected; nil elements in arrays of a base type rejected; nullable embedded external types nil-safe; `,string` kept out of extra tags; CLI enum completions | generated-code behaviour |
| #3554, #3555 | markdown `--output` as given; serve `--flatten`, `--doc-url` deprecated | CLI users |

Older deprecated flags still accepted: `--with-context` (server), `--all-definitions`, `--skip-struct` (model).

Stale pages found:
- `usage/reference/codegen_options.md`: two "Forthcoming in v0.37.0" notices; still documents `--with-custom-formatter`
  and `--allow-template-override` as live.
- `usage/reference/config_{json,toml,yaml}.md`: every `source:` uses the `asset:` prefix.
- `docs/generate/naming.md` says `--legacy-naming --with-sprig` gives the same code as v0.36. False since #3546,
  #3541 and #3557: see Appendix B.1.

## Trajectory

1. ✅ Settle the facts [🏁] (Appendix B)
   > The page tells users what breaks. Every claim gets checked against a regen or the code.

   1. ✅ Regen diff: v0.36.8 binary vs master with `--legacy-naming --with-sprig`, on a few fixtures (petstore, a
      polymorphic spec, a tag-heavy spec). List every remaining difference by cause.
   2. ✅ Template rename table: list the `define` names in `generator/templates` at v0.36.8 and at master, match them.
   3. ✅ Funcmap diff: keys of the func map at v0.36.8 vs master, in both naming modes, with and without sprig.
   4. ✅ Go API diff of `generator` (apidiff or `go doc`), for programs that embed the generator.
   5. ✅ Minimum go-openapi versions the generated code needs (runtime, strfmt, validate, swag).
2. ✅ Write the section [📚] (uncommitted)
   1. ✅ `migrate/_index.md`: "Migrate to v0.37.0", a checklist (regen with both switches, then drop them one at a
      time; fix config; fix templates)
   2. ✅ `migrate/naming.md`: content of `docs/generate/naming.md`, corrected by step 1.1
   3. ✅ `migrate/options.md`: deprecated and ignored flags, config changes (`asset:`, `naming`, `templates.sprig`,
      `formatting.gofumpt`), layout overrides
   4. ✅ `migrate/templates.md`: custom templates: sprig, removed functions, renamed templates and defines, `filepaths/`,
      no auto-import, no protected templates, plugins on windows
   5. ✅ `migrate/generated-code.md`: behaviour changes in generated code (#3557, #3541, formatting, `<tag>ops`)
   6. ⛔ `migrate/library.md`: package `generator` is not meant for library use (A.7)
3. ✅ Fix the stale pages [📚] (uncommitted; config pages regenerated with `swagger init config`, see C.5)
   1. ✅ `codegen_options.md`: drop the "Forthcoming" notices, mark the deprecated flags
   2. ✅ `config_{json,toml,yaml}.md`: drop `asset:`
   3. ✅ Link the new section from `_index.md`, `template_layout.md`, `templates.md` and the generate commands
   4. ✅ Delete `docs/generate/`
4. ✅ Build check and review; merged (c918b0a32)

## Actions

1. ✅ C.1 and C.2 merged in #3560 (9f4d0dd51, 5b783e153).

2. ✅ C.5 merged in #3563
3. ✅ `model_options.md` notice rewritten, merged #3564; probe: v0.36.8 with an empty module cache writes `strfmt.` without its import, v0.37 imports it. Was: check whether v0.37 lifts
   the constraint before rewording
5. ✅ Agree on the open questions (Appendix A)
6. ✅ Step 1: settle the facts

## Achievements

### Settle the facts

1. ✅ Regen diff, template names, func map, Go API and dependency checks (2026-12-07) ⭐⭐
   - found that `--legacy-naming --with-sprig` no longer reproduces v0.36, and why, cause by cause
   - found a doc comment regression (Appendix C.1) and that v0.36-style overrides can be silently ignored

---

## Appendix A: decisions (2026-12-07)

1. ✅ **Location**: top-level `migrate/` section, "Migrate to v0.37.0", high in the menu.
2. ✅ **Library users**: a `migrate/library.md` page if the Go API diff finds changes that matter.
3. ✅ **Upgrade path**: regen with `--legacy-naming --with-sprig`, check the build, drop `--with-sprig`, then
   `--legacy-naming`.
4. ✅ **Release notes**: the v0.37.0 tag message links to the section.
5. ✅ **B.1 differences** (imports, TLS curves, CLI completions, nil check): mention them, not breaking.
6. ✅ **What breaks**: config layouts whose section templates change the generated targets, and custom templates
   calling shipped defines whose names changed. List the functions removed from the func map (CLI templates mostly).
7. ✅ **Go API**: not documented: `generator` is not intended for library use.
8. ✅ **C.1, C.2**: fix both before v0.37.0. Warning text: "... doesn't override anything".
9. ✅ **C.3**: pre-existing, parked.

## Appendix B: facts (2026-12-07)

Probes in the scratchpad: `regen-diff.sh`, `classify.py`, `residue.py`, `override-probe*.sh`, `vet-old-deps.sh`; dumps
in `scratchpad/dump/`. v0.36.8 binary built from `git archive v0.36.8`.

### B.1 `--legacy-naming --with-sprig` vs v0.36.8

Specs: petstore, todolist.discriminators, todolist.enums, todolist.schemavalidation, bitbucket (server, client, cli).
The output is not byte-identical. Every difference has one of these causes:

| Cause | Where | PR |
|---|---|---|
| import grouping: std, go-openapi, target module, others | almost every file | #3546 |
| TLS `CurvePreferences: P256` removed | `restapi/server.go` | #3541 |
| CLI enum completions as `[]string{...}` literal, no `encoding/json` | `cli/*_model.go` | #3557 |
| nil element check in arrays of a base type | e.g. `models/kennel.go` | #3557 |
| blank line between the doc comment and an `AdditionalProperties` field (bitbucket: 56 places, both modes) | models with `allOf` + additionalProperties | regression, C.1 |

All trees `go vet` clean in the three modes (cli excluded: cobra not in the module cache).

### B.2 Template names (#3545)

- 144 names in v0.36.8, 203 in master. Master names are `<dir><File><Define>`: `define "schemaType"` in
  `schematype.gotmpl` is `schematypeSchemaType`. Full table: [migrate-v0.37-template-names.md](migrate-v0.37-template-names.md).
- A call by the short define name still resolves (master's own `schema.gotmpl` calls `schemaBody`). Only 21 old names
  no longer resolve: the 11 `*Serializer` defines, `docHeaders`, `docModel`, `docModelBodyParam`, `docModelSchema`,
  `docParam`, `docSchemaSimple`, `externalDoc`, `propertyValidationDocString`, `JustBaseTypeBody`, `bindprimitiveparam`.
  A template calling one fails the build: `unresolved template references: "schema" refers to "baseTypeSerializer",
  which it cannot reach`.
- Overrides (probes A-F):
  - a v0.36.8 copy of `schematype.gotmpl` at the same path overrides (v0.36.8 refused it: protected template);
  - renaming the define to the long name (`schematypeSchemaType`) makes the override silently ignored: do not rename;
  - an override at a path master does not use (old `serializers/basetypeserializer.gotmpl`, or `custom/schematype.gotmpl`)
    is silently ignored, exit 0. v0.36 matched overrides by define name wherever the file sat.
- File paths changed only for the 9 serializers (`serializers/basetypeserializer.gotmpl` -> `base-type.gotmpl` +
  `polymorphic.gotmpl`, `allofserializer` -> `all-of`, ...). New: `imports.gotmpl`, 22 `filepaths/*`.

### B.3 Template functions (#3550, #3551)

- Default map: 62 functions. With `--with-sprig`: 267. v0.36.8: 264 (sprig included).
- Gone even with both switches: `path` -> `.ErrPath`, `cmdName` -> `.CmdName`, `cmdGroupName` -> `.CmdGroupName`,
  `mediaTypeName`, `toPackage` (use `toPackagePath` / `toPackageName`).
- New: `asFile`, `asModule`, `asPackageName`, `asPackagePath`, `enumName`, `import`, `sentence`, `varName`.
- Shadowed sprig names: `contains`, `dict`, `hasPrefix` (as in v0.36.8), `split`, `upper` (sprig's in v0.36.8, codegen's
  now: same behaviour).

### B.4 Minimum versions

Master output builds against v0.36.8's deps (runtime v0.33.5, strfmt v0.27.4, validate v1.0.3): no new minimum.

### B.5 Go API of `generator`

- Removed: `Asset`, `AssetNames`, `MustAsset`, `BytesToYAMLv2Doc`, `DefaultFuncMap` (took an internal type: never callable
  from outside), `DefaultSectionOpts`, `MarkdownOpts`, `MarkdownSectionOpts`.
- `GenerateMarkdown(output, models, ops, opts)` -> `GenerateMarkdown(models, ops, opts)`; output in `opts.MarkdownOutput`.
- `GenOpts`: `IncludeCLi` -> `IncludeCLI`; removed `AllowTemplateOverride`, `WithCustomFormatter`; added `Formatting`,
  `IsMarkdown`, `LegacyNaming`, `MarkdownOutput`, `WithSprig`. New types `FormattingOpts`, `GoFumptOpts`, `NamingOpts`,
  `TemplatesOpts`.

## Appendix C: defects found

1. ✅ (fixed, uncommitted) **Detached doc comment** on `AdditionalProperties` fields of `allOf` members. Cause: #3545
   turned `validation/structfield.gotmpl` into a file-level template whose body ends with a newline; `structfield.gotmpl`
   relies on it, but the first block of `schemabody.gotmpl` (lines 26-30) adds its own newline before the field name.
   Fix: `{{-` on those three names. Legacy regen now matches v0.36.8 on models; test in `TestGenerateModel_WithAllOf`.
2. ✅ (fixed, uncommitted) **Silent override drop**: `GenOpts.warnIdleTemplateFiles` (prepare.go) logs
   `warning: template "x" in --template-dir doesn't override anything` for a file at no shipped or contrib path whose
   templates the run does not render. Silenced by `-q`, like other warnings. Does not catch a define renamed inside a
   file at a shipped path (probe B). Test in `TestTemplates_CustomTemplates`.
3. ➡️ (moved to `../go-swagger-defects.md` item 4) **Operation name collision** (pre-existing): bitbucket declares `/addon/linkers/{linker_key}/values` and `.../values/`
   without `operationId`; both get the same name and one file overwrites the other. Which one wins changed in v0.37.
4. ✅ (fixed in codegen v0.0.10, #78; go-swagger bump and doc merged in #3562) **Single-define override breaks cross-file calls.** A body-only file
   at `schematype/schemaType.gotmpl` declares `schematypeSchemaType` as an asset template, with no bare name. The
   `siblings` index of `resolve.go` lists only `define` statements, so `{{ template "schemaType" }}` from
   `schemabody.gotmpl` no longer resolves: `unresolved template references: "schema" refers to "schemaType"`.
   The documented case (`schemavalidator/primitivefieldvalidator.gotmpl`) works because only its own file calls it.
   Fix in codegen: an override of a define should keep the bare name of the define it replaces. Fix: `parseAssets` gives an asset at a define's address the define's
   `owner` and `bare`. After a codegen release: bump go-swagger, drop the copy-the-whole-file advice in
   `migrate/templates.md`. Migration page advises
   copying the whole file meanwhile. Probe: `scratchpad/define-probe.sh`.
5. ✅ (fixed, merged #3563; Fred chose "readable keys only": no layout) **`swagger init config` output is not a usable config.** It dumps `GenOpts` as JSON
   keys; the config reader (`GenOpts.readConfig`) unmarshals only `layout`, `formatting`, `naming`, `templates`. The
   dump puts the layout under `sections:` (ignored), writes `formatting.gofumpt.langversion` where the reader expects
   `lang_version`, and writes `legacynaming`/`withsprig` at top level (ignored). The `config_*.md` reference pages show
   this output. Fix: dump a `LanguageDefinition` (layout + formatting + naming + templates) with mapstructure names.


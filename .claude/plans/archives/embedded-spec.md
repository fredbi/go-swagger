> [!NOTE]
> **Archived 2026-12-13** — done. Examples are regenerated once, before the release (release plan).
> Last revision: 2026-12-10 (reviewed)

# Embedded spec

## Summary

A generated server embeds two copies of the spec in `restapi/embedded_spec.go`: `SwaggerJSON` (the original root
document) and `FlatSwaggerJSON` (the flattened one). Both are wrong in a different way:

* `FlatSwaggerJSON` is serialized after model generation has mutated the spec (`makeNewStruct` adds definitions), so
  it changes from one build to the next (eve-online, `go-swagger-defects.md` D6) and carries codegen artefacts.
* `SwaggerJSON`, which the server publishes as `/swagger.json`, keeps the relative `$ref`s of a multi-file spec
  (`paths/test.yaml`, …), which nobody serves: the published doc does not resolve.

Decision (Fred, 2026-12-10): **only the flattened spec matters.** Embed one document: the spec as flattened for
generation, captured before model generation touches it, written as a `swagger.json` asset next to
`embedded_spec.go` and embedded with `//go:embed`. The runtime routes and serves docs from it.

## Context

What the runtime reads today (go-openapi/runtime `middleware`):

| Use | Reads | Source |
|---|---|---|
| router, analyzer, security, untyped binders | `Document.Spec()` | `FlatSwaggerJSON` |
| doc UI title | `Document.Spec().Info` | `FlatSwaggerJSON` |
| served `/swagger.json` (`docui.UseSpec`) | `Document.Raw()` | `SwaggerJSON` |

`main.go` builds the document with `loads.Embedded(SwaggerJSON, FlatSwaggerJSON)`. The runtime uses
`analysis.New(spec.Spec())`, which does not follow remote `$ref`s: routing needs a self-contained spec. Serving a
spec with relative file `$ref`s does not work either (unless they all point at published https URLs). So one
self-contained document fits both uses.

The flattened spec is self-contained in every generation mode: minimal and full flatten pull remote `$ref`s into
`definitions`; expand inlines them. Model generation only adds definitions for go structs (`…Items0`,
`…OKBody`), which neither routing nor docs need.

Plumbing found:

* `support.go` marshals `a.SpecDoc.OrigSpec()` and `a.SpecDoc.Spec()` when it builds `GenApp`, after models are built.
* `sections.go`: `embedded_spec` (`swaggerJsonEmbed`) is in the server application section unless `--exclude-spec`.
  `TemplateOpts` has `FileName` and `SkipFormat` (used by the markdown section), so a json asset fits the render plan.
* `--exclude-spec`: `main.go` loads the spec at run time instead (`loads.AddLoader` for YAML); no embedded file.
* `//go:embed` cannot target `json.RawMessage` (a defined type, not an alias): embed into `[]byte`, then set the
  exported variables from it.
* contrib stratoscale `configureapi.gotmpl` analyzes `SwaggerJSON` directly.

## Trajectory

> Reviewed with Fred 2026-12-10: (a) light tests, no full server generation for determinism; (b) one exported
> variable, `[]byte`, embedded directly; the second one is removed, not deprecated; (c), (d) as proposed; (e) added: a
> commented hint in `configure_api.go` to serve another spec.

1. ✅ Capture the flattened spec at the right time (595dc994a, 2026-12-10)
   * `newAppGenerator` marshals the flattened document right after `analyzeSpec`, before `GatherModels` and model
     building (`appGenerator.flatSpec`, `marshalFlatSpec`); `makeCodegenApp` embeds those bytes.
     The client generator leaves it empty: no client template embeds the spec.
   * 🏁 `generator/embedded_spec_test.go`:
     * eve-online: 4 captures, identical (2.5s, no server generated);
     * `testdata/codegen/anonymous-items.yaml`: `makeCodegenApp` adds `ListThingsOKBodyItems0` and
       `…TagsItems0` to the spec, the embedded spec holds neither. Fails against the old marshal-after-models code.
   * Examples' `embedded_spec.go` change for specs with anonymous structs: regen once, after step 2.
   * Dropped: comparing with a standalone flatten; it would repeat the `specs.Analyzer` options in the test.
2. ✅ One embedded document, as an asset (3013a4827, 2026-12-10)
   * `swaggerJson` template (`swagger_json.gotmpl`, `filepaths/swagger_json.gotmpl`) writes `restapi/swagger.json`,
     `SkipFormat`, in the server application section before `embedded_spec`, unless `--exclude-spec`.
   * `swagger_json_embed.gotmpl`: `//go:embed swagger.json` into `var SwaggerJSON []byte`. `FlatSwaggerJSON` removed,
     from the generated code and from `GenApp` (custom templates using `.FlatSwaggerJSON` break: release notes).
     `generateReadableSpec` removed: no more spec text in a Go string literal.
   * `main.gotmpl`: `loads.Analyzed(SwaggerJSON, "")`. contrib stratoscale unchanged, generated and built by hand.
   * (e) `configureapi.gotmpl`: commented `handler = docui.ServeSpec(mySpec, handler)` in `setupGlobalMiddleware`
     (it runs before the runtime's own `/swagger.json` handler). Not in `autoconfigureapi.gotmpl`: it delegates to
     the user's implementation.
2b. ✅ `--exclude-spec`: flatten at startup (3013a4827, 2026-12-10)
   * `server.gotmpl` (with `--exclude-spec`): `LoadFlatSpec(path)` loads JSON or YAML (the YAML loader `init` moved
     there from `main.go`), runs a minimal `analysis.Flatten` with `BasePath` = the spec file, marshals, then
     `loads.Analyzed`. Errors name the spec file. `main.go` calls it instead of `loads.Spec`.
   * Harness `exclude_spec_multi_file_2469`: routes `GET /test/1`, serves local `$ref`s only, error names the file,
     no `swagger.json` written. With the flatten taken out: `no router is configured`.
   * Built by hand with go-flags, pflag and flag; the go-flags binary run with `--spec` on the #2469 tree: 501 on
     `/test/1`, `/swagger.json` with `#/definitions/error` and `#/definitions/testModel` only.
   * Docs: `--exclude-spec` says what it is for and that the spec is flattened.
3. ✅ Tests (3013a4827)
   * `TestServer_EmbeddedSpec` (embed file), #1816/#1824 tests now render `swaggerJson` and check valid JSON,
     `TestTemplateRoots`: `--exclude-spec` drops `swaggerJson` too.
   * Harness `multi_file_spec_2469`: server from the #2469 `valid/` tree routes `GET /test/1` (501) and serves a
     spec with local `$ref`s only. With the original spec embedded instead: the runtime panics `no router is
     configured` (0 operations).
   * Harness `custom_served_spec`: the configure example uncommented serves `mySpec` and still routes. Fails when
     another document is served.
   * Test programs #1943, #1472 moved to `loads.Analyzed`.
4. ⏳ Docs and release notes
   * ✅ Docs: server layout tables, `--exclude-spec`/`--skip-support`, template layout example (`swagger_json` entry),
     FAQ and server-configuration examples (`loads.Analyzed`), docgen "Serve another spec".
   * 📝 Release notes: `restapi/swagger.json` added; `SwaggerJSON` is `[]byte` and holds the flattened spec (the
     served doc changes: flattened definitions, local `$ref`s); `FlatSwaggerJSON` removed (generated code and
     `GenApp`); `loads.Embedded(SwaggerJSON, FlatSwaggerJSON)` → `loads.Analyzed(SwaggerJSON, "")`; custom layouts
     listing `embedded_spec` must add the `swagger_json` entry.
   * ✅ `go-swagger-defects.md` D6 marked fixed.
   * 📝 Regenerate examples once, on the full `release-v038` branch before release (Fred, 2026-12-10): every
     `embedded_spec.go` changes and a `swagger.json` appears next to it.

## Actions

1. ✅ Step 1 alone first (capture point + light tests): it fixes item 6 even before the asset change.
2. ✅ Step 2 + tests, including (e), and step 2b (`--exclude-spec` flattens at startup) (3013a4827).
3. 📝 Docs, release notes.

## Achievements

_None yet._

## Appendix: open points

* ❌ Custom `layout:` configurations that replace the server application section and list `embedded_spec` without
  the new asset will fail to compile (`pattern swagger.json: no matching files found`). Release notes; maybe make
  the template detect it? 🔍
* 🔍 Asset file name: `swagger.json` in the server package (`restapi/`) is the obvious choice; `//go:embed` cannot
  reach outside the package directory.
* ✅ `--exclude-spec` stays (Fred, 2026-12-10). Purpose: drive the runtime from a spec file loaded at startup, to
  change what needs no regeneration (security of existing operations, unpublish an operation, change a route).
  With it, no `swagger.json` asset and no `embedded_spec.go` are written; `main.go` loads the `--spec` file. The same
  single-document rule applies: what the runtime routes on is what it serves.
* ✅ Limitation found (probe 2026-12-10), fixed by flattening at startup (Fred, 2026-12-10, step 2b):
  `loads.Spec` + `analysis.New` do not follow a remote `$ref` on a path item. On the #2469 `valid/` tree
  (`/test/{testId}: $ref: paths/test.yaml`) analysis finds 0 operations; after `doc.Expanded()` it finds 1.
* ♥️ Client generation does not embed the spec; no change there.

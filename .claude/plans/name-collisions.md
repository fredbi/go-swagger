> [!NOTE]
> Last revision: 2026-12-22 — #1857 items 1–4 committed (`671a725f0`); item 5 on hold (Fred doubts the pattern).
> Earlier: #1098 committed (`d94b15803`); #1857 design from Fred's decisions. Earlier the same day: plan
> opened, probe of #1857 across all generated types.

# Name collisions (#1098, #1857)

## Summary

Two issues about names, both candidates for v0.39.0.

* #1098: definitions with the same name. Already covered on every path that can drop a definition: `flatten`, `mixin`
  and `generate spec` (codescan) rename or drop, and report it. One test pins it down.
* #1857: a field generated from the spec takes the name of a field or a method the templates generate on the same type.
  The code does not compile, and generation reports nothing. The probe broke 8 kinds of generated types, not only
  `Validate`.

## Context

### #1098: where definitions can collide

| Path | Handled by | Diagnostic | Test |
|---|---|---|---|
| `flatten`, `generate` with remote `$ref` | analysis `Flatten` | `flatten.generated-name`, `flatten.name-conflict` | `TestFlattenDiagnostics` (generator, commands) |
| `mixin` | analysis `MixinWithOptions` | `mixin.conflict`, `mixin.duplicate` | `TestMixinDiagnostics` |
| `generate spec`, same type in 2 packages | codescan reduce stage | `validate.colliding-model-name`, `scan.renamed-definition` | `TestSpecFileNameCollisions_Issue1098` (new) |

### #1857: probe (2026-12-22)

Specs in `scratchpad/p1857` (models) and `scratchpad/p1857b` (operations). Generated with `release-v039`, then `go build`.

| Generated type | Spec name that breaks it | Go error |
|---|---|---|
| model | property `validate`, `contextValidate`, `marshalBinary`, `unmarshalBinary` | field and method |
| model with `additionalProperties` | property `marshalJSON`, `unmarshalJSON` | field and method |
| subtype of a discriminator | property `setName` when the base has `name`; `validate` | field and method (getters/setters of the base) |
| client parameters | parameter `httpClient` | field redeclared (`HTTPClient`) |
| client parameters | parameter `defaults` | method redeclared (`WithDefaults` / `SetDefaults`) |
| client response | header `code`, `error`, `isSuccess` (and the other `Is*`) | field and method |
| client response | header `payload` | field redeclared |
| server parameters | parameter `httpRequest` | field redeclared (`HTTPRequest`) |
| server response | header `payload` | field redeclared, then `WithPayload` / `SetPayload` redeclared |
| server URL builder | parameter `build`, `must`, `stringFull`, `basePath` | field and method |

Three kinds of collisions: field and method, field and field, method and method (`With<Param>` against a fixed `With*`).

Precedent: `paramMappings` already renames the client's `timeout` and `context` fields when a parameter takes the name
(`timeoutVarNamePreferences`), with a `CodeParameterRenamed` hint. Nothing else is protected.

The method sets depend on the kind of type and on options (`--skip-validation`, `--strict-responders`, …). Custom
templates can add more methods.

## Trajectory

1. ✅ #1098: test for `generate spec` (`TestSpecFileNameCollisions_Issue1098`, `d94b15803`, closes #1098)
2. ✅ #1857: reserved names per kind of generated type, suffix rule, warning `codegen.name-conflict`
3. ✅ #1857: `--stop-on-name-conflict`, in `goCodegenOptions` (every command that generates Go code)
4. ✅ Tests [🏁]: `fixture-1857.yaml`, built as server and client, with and without getters/stringer/strict responders.
   🔍 The sync test with the templates: on hold, the pattern needs refining (Fred, 2026-12-22)
5. ✅ Docs [📚]: usage pages, codegen options (Diagnostics), FAQ entry, v0.39 migration note

## Actions

### Decisions (Fred, 2026-12-22)

* Prevent, like `timeout`: rename the Go name of the field, and report a **warning**. The code always compiles.
* Suffix rule, then a numbered suffix as last resort.
* The way out for the author: `x-go-name`. The warning says so.
* `--stop-on-name-conflict` turns this warning into an error that stops generation.
* The function that holds the lists says, in its comment, that it must change with every new generated method.

### Design

1. 📝 **Reserved names**, one file `generator/reserved_names.go`, one function per kind. Two parts in each list:
   * fixed names, from the templates;
   * names derived from the other members of the same type: `Get<P>` (with `--with-getters`), `Set<P>` / `<P>` of the base
     properties on a discriminator subtype, `With<P>` / `Set<P>` of the other client parameters and server headers.

   | Kind | Fixed names | Derived names |
   |---|---|---|
   | property of a model or inline struct | `Validate`, `ContextValidate`, `MarshalBinary`, `UnmarshalBinary`, `MarshalJSON`, `UnmarshalJSON` | `Get<P>`; on a subtype `<B>`, `Set<B>` |
   | parameter (shared by client params, server params, URL builder: one Go name) | `HTTPClient`, `Defaults`, `WriteToRequest`, `HTTPRequest`, `BindRequest`, `Build`, `Must`, `String`, `BuildFull`, `StringFull` | `With<P>`, `Set<P>`, `Get<P>` |
   | response header (shared by client and server responses) | `Payload`, `GetPayload`, `Code`, `IsCode`, `IsSuccess`, `IsRedirect`, `IsClientError`, `IsServerError`, `Error`, `String`, `StatusCode`, `WriteResponse`, `<Op>Responder` | `With<H>`, `Set<H>` |

   `timeout` and `context` keep their own rule: the internal field moves, the parameter keeps its name.
2. 📝 **Rename**: `<Name>Field` for a property, `<Name>Param` for a parameter, `<Name>Header` for a header. If that is taken
   too: `<Name>Field2`, `<Name>Field3`… Hook points: the property `GoName` in `model.go`, `paramMappings` in
   `operation.go` (`idMapping`), the header `GoName` in the response builder.
3. 📝 **Warning** `codegen.name-conflict`, JSON pointer to the property, parameter or header: `property "validate" is
   named ValidateField: the generated type has a method Validate. Set x-go-name to choose the name`.
4. 📝 **`--stop-on-name-conflict`**: `GenOpts.StopOnNameConflict`; the rename returns an error instead, and the build stops
   on the first conflict.
5. 📝 **Sync test** (prototype in Python, 2026-12-22: 85 method names over the templates, without `contrib/` and `cli/`):
   * For each line of `generator/templates/**/*.gotmpl` with `func (`: replace each `{{…}}` action with `*`, then match
     `func \([^)]*\) *([A-Za-z*]+)\(`. Template names come out as patterns: `With*`, `Set*`, `Get*`, `*Responder`, `*`.
     No receiver spans two lines today.
   * A map from template file to kind: `schema*.gotmpl`, `serializers/*` → property; `client/parameter`,
     `server/parameter`, `server/urlbuilder` → parameter; `client/response`, `server/responses` → header. Every other
     file → the allowlist of types without spec fields (`server/builder`, `server/server`, `client/facade`, …).
   * The test fails when a method of a file is not in the reserved names of its kind, nor in the allowlist. The message
     names the file, the method and `reserved_names.go`.
   * Guard: the test fails on a line with `func (` that the regex cannot parse, e.g. a receiver on two lines. Today every
     such line parses.
   * Limit: a method in a `{{ define }}` used by several kinds counts for the kind of its file.

### Note: lists by options

The lists follow `GenOpts` (Fred): `--skip-validation` drops `Validate` and `ContextValidate`, `--with-getters` adds
`Get<P>`, `--strict-responders` adds `<Op>Responder`. So a field gets renamed only where the code would not compile, as
the triage rule asks. Caveat: models generated twice with different options can get different field names. Say it in the
docs of the flag.

### Out of scope

* `generate cli` (parked) and the contributed templates
* Method against method between two generated methods (none found)

### Implementation notes (2026-12-22)

* `generator/reserved_names.go`: `memberNames.resolve` (fixed, derived and scoped names; suffix then number; sorted, so
  stable), `propertyNames` / `typeMethods`, `parameterNames`, `headerNames`, the builder hooks.
* Properties: `buildProperties` resolves the names first; `NewStructBranch` and `makeGenSchema` read `goName`. Inline
  `allOf` members get the enclosing type's methods (`ownerReserved`). Subtypes reserve `<B>` / `Set<B>` of the base
  properties (`ParentRef` chain); base types reserve `Set<P>`.
* Parameters: `paramMappings` renames in `idMapping`, after the location deconfliction. URL builder names apply to path
  and query parameters only (`scoped`).
* Headers: `MakeResponse` resolves the names, `MakeHeader` takes the Go name.
* `x-go-name` (Fred, 2026-12-22): the author's name is kept as written. A conflict is still reported, as a warning that
  the code does not compile (an error with `--stop-on-name-conflict`). Before, the generator renamed it and advised to
  set `x-go-name`.
* Not covered: the location of a property of an inline `allOf` member points at the definition, not the member.

### Checks (2026-12-22)

* 97 specs of `hack/codegen-testdata.yaml`, server and client: no rename (only non-compiling code changes)
* The binary before the change fails on the fixture (9 build errors); with the renames disabled, the fixture test fails
* All tests pass, lint 0 issues, doc site builds

## Achievements

1. ✅ #1098 test (2026-12-22), `d94b15803`
2. ✅ #1857 items 1–4 (2026-12-22), `671a725f0` (fixes #1857)

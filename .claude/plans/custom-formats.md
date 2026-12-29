> [!NOTE]
> Last revision: 2026-12-29
> **Resume here:** draft PR #3709 holds all of step 5 and closes #972. Branch `feat/swagger-build`, worktree `.worktrees/fix/plugin-formats`,
> rebased on master 27e337ad1 on 2026-12-29 and pushed. `swagger build` (C) is committed (c46bf44ca, fa8ab196d) and
> pushed on 2026-12-29. Next: look at CI, then B, as one more commit. D2 stays open.
> Example (asked by Fred, 2026-12-29): `custom-formats/` in go-swagger/examples, `sku` and `price`, no config file. Worktree
> `.worktrees/custom-formats` of that repo, branch `feat/custom-formats`, committed `3d1110e`, NOT pushed (Fred, 2026-12-29). ❌ Merge it after #3709: its regeneration runs `swagger build`,
> which the `swagger` of any other PR does not have. Goes with `SWAGGER_SOURCE` in `regen-examples.yml` and a link in the docs (both in #3709, pushed as `ed8a98207`).
> Step 4, the `formats:` section: basics settled by Fred, checked with a prototype. Q14, Q15 settled. ✅ Merged, #3670 (2026-12-27).

# Custom formats: a config section, then real Go types at generation time

## Summary

Let users map a swagger `format` to their own Go type (#732), and optionally teach spec validation to check it (#972).

- **Config** (`formats:` in the config file) gives the generator what it needs to write code. Plain data: works in released
  binaries.
- **Registry** (`strfmt`) gives `validate` what it needs to check a value. A custom one comes from the types of the user, linked in a `swagger` that they build, or in a Go plugin. Optional.

Two consumers, two interfaces, both in `strfmt`. The config section is an implementation of the codegen one: it comes last, once the
interfaces hold.

## Context

**Origin.** PR #3624 (config section) has the right idea and a partial implementation. PR #3625 (a plugin returning the same
strings as
the config) adds nothing to it. Both get closed, with credit for the config idea: see appendix B.

**Who needs what.**

| Consumer | Needs | `reflect`? |
|---|---|---|
| `validate` | is this format known for this swagger type; is this value valid; which schema type and format is this Go value | yes |
| go-swagger | Go type, import, zero value, how to write a literal, scalar or not, string underneath or not | no |
| `runtime` | `GetType` (`middleware/parameter.go:219`) and `Add` (`middleware/untyped/api.go:94`), untyped API only | yes |
| generated code | `Add` (`RegisterFormat`), `Parse`; `FormatOf` through `validate` | no |

So `runtime` does call the registry, in the untyped API; everywhere else it only passes it along. And every generated server calls
`formats.Add` on a field typed `strfmt.Registry`. The draft that removes `Add` and `GetType` from `Registry` breaks both.

**Spec validation today.** An unknown format is skipped, with no warning. The format check runs on strings only: a registry cannot
check a `number`/`decimal`, even with a plugin.

**Generator today.** The facts about a format are spread over `formatMapping`, `customFormatters`, `nonScalarFormatters` and
`zeroes`
(`generator/formats.go`), plus `stringFormats` on `feat/enum-data-model`. Templates also guess "string underneath" by searching
`("` in `.Zero`. They already disagree on master: `ulid` is missing from `customFormatters`, so a `ulid` query parameter does not
compile.
`currency`, `country`, `cidr` and `uuid7` are in `strfmt` and unknown to the generator.

**Where the zero value is used.** Default values of parameters and response headers (`defaultsvar.gotmpl`, `defaultsinit.gotmpl`,
`server/parameter.gotmpl`, `server/responses.gotmpl`), and a nil payload (`server/responses.gotmpl:230`). `schema.gotmpl:57` and
`schemavalidator.gotmpl:864` only read it for the `("` test.

## Trajectory

> Order settled with Fred, 2026-12-25: the interface first, in `strfmt` and `validate`. Then go-swagger. The config comes last, as a
> registry that only serves codegen.

1. ✅ `strfmt`: design the interfaces
   > Approved by Fred and committed locally on `strfmt` branch `feat/codegen-registry` (2026-12-25), not pushed.
   > Another round, later: export the concrete types (`DefaultFormats`, `KnownFormat`), as in Fred's `extended-registry` draft.
  > Sketch: [`registry_sketch.go.txt`](custom-formats-cases/registry_sketch.go.txt). `ExtendedRegistry` joins the three parts.

  1. `Registry`, for runtime. `GetType` comes back (`runtime` untyped API). `Add` stays
  2. `SchemaRegistry`, for `validate`: Go type of a format for a swagger type, and the reverse. Uses `reflect.Type`
  3. `CodegenRegistry`, for go-swagger: one call returns a `GoFormat` record. No `reflect.Type`
  4. `GoFormat` holds: registry name, swagger type, Go type, package, what the type is made of (string, integer, float, bool,
     other), zero value, `Ordered`, registered or not
  5. `Ordered` is a fact of the record: none, native (`<`), `Cmp(T)` or `Cmp(*T)`. The generator reads it and never looks at the Go
     type, so a config file can state it. It is enough to write the comparison inline or to call a helper of `validate`
  6. The `strfmt` implementation fills the record from the Go type, with a few overrides (C1, C2)
  7. A format applies to one swagger type, as in JSON schema. `Add` registers string formats, as today. Number and integer
     formats get their own registration method
  8. `Ordered` is none unless that swagger type is `number` or `integer`. `duration` is a string format: no `minimum`, although its Go
     type is an `int64`. An author writes `type: integer, format: int-duration`, on another Go type, which may be native

2. ✅ `validate`: use `SchemaRegistry`
   > Approved by Fred, committed locally in three commits on `feat/schema-registry` (2026-12-27), on top of the four of validate#340.
   > The `strfmt` require waits for its release: the `replace` stays uncommitted in the worktree.
  1. Replace the type switch of `schemaInfoForType` with the registry lookup (C3, C4, C5)
  2. Check formats on numbers too, when the registry has one for that swagger type (C8)
  3. Add the generic `minimum` and `maximum` helpers for types with `Cmp`
  4. Warn on an unknown format

3. ✅ go-swagger: use `CodegenRegistry` (merged with #3663, except "Registered" in item 2: see step 4)
  > Draft for review, uncommitted: worktree `.worktrees/feat/format-registry` (2026-12-27), `replace` to the `strfmt` and `validate` worktrees.
  > Done: `GenOpts.formatRegistry()` is the only place that picks the registry, always `strfmt.Default` for now (Fred: no public
  > option yet); it also validates the spec. The strfmt tables, the `objectid` exception and the `("` test are gone. Go types from
  > other packages work. Number formats work in every position (C19). Generated code is identical on 474 test specs.
  > `strfmt` side: worktree `feat/number-formats` (committed locally 2026-12-27), `BigInt`, `BigFloat`, aliases `objectid` and `ObjectId`.
  > Replace the five tables and the `("` test on `.Zero`. No output change, except the `ulid` fix.

  1. `resolvedType` carries the `GoFormat` record, and templates read it. No second flag next to `IsCustomFormatter`
  2. "Registered" decides between `formats.Parse` plus `FormatOf`, and `UnmarshalText` alone
  3. `Ordered` decides if and how `minimum` and `maximum` are generated. Any other unsupported validation: dropped, with a
     warning that names the property and the validation

4. ⏳ `formats:` config section (#732): one PR
  > ✅ Merged as #3670, #732 closed (2026-12-27). Was in worktree `.worktrees/feat/config-formats` (2026-12-27). Items 1 to 5 done; no change needed in the
  > playground. The test `TestCustomFormats_Run` runs a generated server and client. Also fixes a client panic on master: response
  > header with an array of a `strfmt` type (separate commit).
  > The section mirrors `strfmt.GoFormat` and mocks a `CodegenRegistry` for the generator. It extends or overrides the default formats.

  1. 📝 Config: read and check the section, build the overlay in `formatRegistry`
  2. 📝 Aliases: generated code passes `GoFormat.Format` to `Parse` and `FormatOf`, not the name in the spec (C29)
  3. 📝 Imports: several packages in one file, name conflicts (`alias`)
  4. 📝 Diagnostics: an entry the spec never uses
  5. 📝 Docs with a complete type package, playground [📚]

5. 🔍 Real Go types at generation time (#972) [🧪]
  > A builder, `swagger build`, makes a new `swagger` with the packages of the user, or a Go plugin. Studied and prototyped on
  > 2026-12-28: see "Design of step 5".

  > Items below follow "Detailed plan of step 5".

  1. 📝 PR A: move the command line to `cmd/swagger/app`
  2. ⏳ #3705: plugin loader, registry per run, registration in generated code
  3. 📝 PR B: compare the config with the real types
  4. ⏳ (written, to review) PR C: `swagger build`, linked packages, `version`, `self-update`, tests on three systems, docs [🏁] [📚]

## Actions

1. ✅ Step 4: merged as #3670; #3624 closed with thanks (2026-12-27)
   - ❌ Found on master, not fixed: `enum` on a whole array parameter rejects every value, also for plain strings → #3671 (D43)
2. ✅ #3624 and #3625 closed (appendix B)
3. 📝 One PR: step 4, with the acceptance cases as a compile-and-run test [🏁]
4. ⚠️ Step 5: Fred reviews the detailed plan and answers D1 to D3, then PR A
5. 🔍 `validate`: check `enum` values against the format (go-openapi/validate)
6. ⚠️ PR #3705 (same author as #3624): the plugin half of step 5. Read, not run. Reuse it, builder on top. Changes requested 2026-12-28
   - Reusable: registry per run, `configRegistry` passes aliases to the registry underneath, `-p` for `swagger validate`, plugin with formats only
   - ❌ A format known to the plugin only: the generator writes its Go type, and nothing registers it in generated code. Ask to register it, not to
     reject it (P2)
   - ❌ An alias that hides a `strfmt` format is no longer validated when no plugin registers its target (by reading)
   - ❌ Docs don't mention cgo nor the other shared dependencies; "Fixes #972" is too early
   - ❌ An entry with only `format` and `aliases` accepts a format of the plugin, without `go_type`: same missing registration (by reading)
   - No check of the config against the real type (P5): for us, with the builder
   - Fred, 2026-12-28: don't mention our prototype in public comments. "#972 is not done: most users can't load a plugin unless they
     build from source. We plan for more additions there."
   - ⏳ 2026-12-29, new commit 2d5d6a7a4: the four points are covered (read, not run; CI waits for approval). Left, for our commit:
     - ❌ package names: models use the raw name of the package. Two packages `custom`: no compile. A package `errors`: the generation stops
       (both checked in our tree). Constructors: the second import replaces the first (by reading). Fix: plugin formats go through
       `formatConfigBuilder`, like the config entries
     - ❌ a type in the `main` package of the plugin is an error even if a config entry gives the type for generated code (by reading)
     - cleanups: double lookup of `RegisterFormats`, cache of plugins, temporary directories of the tests
     - all commits are authored and signed by "Cursor Agent": our rules want a human author
7. 📝 `strfmt`, next move (Fred, 2026-12-28): add `CloneRegistry()`. `NewFormats()` only copies `Default`, and returns a `Registry` that
   callers must assert to `ExtendedRegistry`
   - Maybe extend `CodegenRegistry`, to make registration from a plugin easier (Fred, 2026-12-28)
   - Proposed 2026-12-29: `CodegenRegistry` lists its formats, e.g. `AllGoFormats() iter.Seq[GoFormat]`. Today go-swagger wraps the registry
     (`formatRecorder`) to know what a plugin added. Not needed to go on. Also: `GoFormat` returns false for a type that is generic or not
     exported, without the reason; the name of a validator is lost
8. 📝 Tell #972 that the plan is a builder: the comment on #3625 announced a plugin (ask Fred first)

**`Cmp` prototype.** A generic helper takes any value with a `Cmp` method and a bound of the same type, built from its text with
`UnmarshalText`: nothing goes through `float64`. OK with `shopspring/decimal`, `big.Int`, `big.Rat` and `cockroachdb/apd`.
`multipleOf` has no common method: it keeps the warning.

## Design of the `formats:` section

Every key, with comments: [`formats-config.yaml`](custom-formats-cases/formats-config.yaml).

**Principle (Fred, 2026-12-27).** The section states the fields of `strfmt.GoFormat`, and `aliases` in addition. The generator reads it
through `CodegenRegistry`, like any other format. The config never replaces the real types: they live in a package that the generated code
imports. Spec validation does not know these formats and warns; that changes with the plugin.

**What the user provides.** A package with the types:

- a string format implements `strfmt.Format`; a number or integer format implements `strfmt.NumberFormat` (`MarshalJSON`,
  `UnmarshalJSON`, `String`, all with a JSON number);
- no registration: generated code does it from the config (Fred, 2026-12-27; details in Q15);
- a builtin (`int`) or a type that lacks these methods needs a wrapper. `go_type` without `package` is an error.

**Shape.** A list. Viper puts map keys in lower case and splits them on dots; a list keeps the names. `package` and `alias` are flat.

**Aliases.** An alias resolves to the record of its entry, with `Format` set to the main name. Generated code only uses the main name at
runtime, so one name is registered.

**Checks, before anything is written:** unknown key, unknown value of an enumerated key, missing `type`, `go_type` or `package`; the
same name twice among all formats and aliases; the same Go type in two entries (use `aliases`). So names and types stay one to one
per swagger type: a name has one type, and a type has one entry. Names are compared as `strfmt` normalizes them: `date-time` and
`datetime` are the same.

**Precedence.** Config, then plugin, then built-in.

**Prototype (2026-12-27, scratch copy of master).** Overlay registry, package with a `Decimal` that wraps `shopspring/decimal` and a string
`SKU`, both registered in `init()`. Query, query array, default, body, `minimum`, `enum`, `uniqueItems`: valid values accepted, invalid ones
rejected, with no other generator change. The alias only works with item 2 of step 4: 3 template files, one method.

### Acceptance

Specs are generated by the scripts in [`custom-formats-cases/`](custom-formats-cases/). Each must generate, compile and, where
listed, run.

| Case | #3624 | Target |
|---|---|---|
| plain property, array, map, `allOf`, discriminator, tuple | ✅ | same |
| named definition of an external type | ❌ reads fail, writes `{}` | round trip |
| external type: array in query, default, response header, response header array | ❌ no compile | works |
| external type or `currency` as the whole body (server) | ❌ no compile | works |
| external type with `minimum`, `multipleOf`, `pattern`, `minLength` | ❌ no compile | compiles, with a warning per dropped validation |
| external type with an enum in query | ❌ rejects valid values | works |
| `currency` default in query or response header | ❌ generation fails | works |
| `currency` enum in a model | ❌ no compile, as `date-time` on master | works |
| `strfmt` string enum in query | ❌ no compile, same on master | works |
| `go_type: int` or `string` | ❌ no compile | an error: a wrapper type is required |
| alias, of a custom format and of a `strfmt` format | ❌ rejects all values | works |
| type package without any registration, server and client | - | works |
| import path ending in `/v3` | ❌ no compile without `alias` | works, or an error asking for `alias` |
| mixed-case format name (`bigDecimal`) | ❌ ignored | works |
| builtin format (`double`) | ❌ ignored | works |
| `ulid` in query | ❌ no compile, same on master | works |

## Design of step 5: real Go types at generation time

**Goal.** #3670 describes Go types that the generator never sees. With the real types it could:

1. check `default`, `enum` and `example` values with the custom types, instead of `--skip-validation` or a panic of the generated code;
2. reject a type that lacks the methods of `strfmt.Format` or `strfmt.NumberFormat`, before it writes anything;
3. find `underlying`, `zero`, `ordered` and `multiple_of` itself (`strfmt` does it by reflection), so the config needs fewer keys;
4. give `swagger validate` the same formats.

**Facts, measured on master (2026-12-28, linux/amd64, go1.27.5).**

| `swagger` binary | plugin | result |
|---|---|---|
| `CGO_ENABLED=0`: release binaries, docker image | any | `plugin: not implemented` |
| cgo | built in the go-swagger source tree | loads |
| cgo | built in a user module, strfmt v0.28.0 | `different version of package …/strfmt/internal/countries` |
| cgo | built in a user module, strfmt v0.29.0 | `different version of package …/go-openapi/errors` |
| cgo, `-trimpath` | built without `-trimpath` | `different version of package internal/goarch` |

A Go plugin needs the same toolchain, build flags and version of every shared dependency as `swagger`. No Windows.

**Options.**

- **A. Go plugin.** `--format-plugin x.so` exports `RegisterFormats(strfmt.ExtendedRegistry)`. Little code, but it never works with
  an official binary, and the user must build in our tree or pin all our dependencies.
- **B. Helper program.** The generator writes a small `main.go` in a temporary directory from the `formats:` section, and runs it with
  `go run` in the module of the user. The helper registers the real types, returns their `GoFormat` as JSON, then answers
  "is this value valid" on stdin and stdout. Works with any binary and on Windows. Needs the `go` command, and runs code of the user.
- **C. Own build of `swagger`.** Export the command line as a function, so that a user writes a `main.go` of a few lines that imports
  their formats. Works everywhere, also for template functions. The user maintains a binary.

**Prototype of B** ([`helper_prototype.go.txt`](custom-formats-cases/helper_prototype.go.txt)). A module with an empty `go.mod` and
the `custom.Decimal` of our fixtures: right `GoFormat`, `1.12` accepted, `1.123` rejected. 0.44 s the first time, with modules in the
cache, then 0.05 s. `-mod=mod -modfile=<temporary copy>` leaves the `go.mod` of the user as it was.
Not tried: a registry in the generator that forwards `Validates` to the helper, with `validate.Spec`. `validate` only calls
`ContainsName`, `Validates`, `FormatType` and `SchemaInfo`, so a stand-in `reflect.Type` should do.

**Round 2 (2026-12-28): a plugin module pinned to the versions of the binary (Fred's idea). It works.**

- `go version -m swagger` lists the toolchain, the build flags and tags, and each dependency with its version: enough to write the `go.mod`.
- Tested: `swagger` with cgo and the release flags, a plugin in its own module, the types in a third module. `validate.Spec` then rejects
  `default: 1.123` for `decimal`.
- The versions need `replace`, not `require`. With `jsonpointer` v1.0.4 in `swagger` and v1.0.5 in the user module, `require` and
  `go.work` both select v1.0.5, and the plugin does not load. `replace` forces v1.0.4 and it loads.
- `-tags` and `-trimpath` must match (`package net`, `package internal/goarch`). `-s -w` and `-X` in `swagger` only do no harm.
- cgo is required: `plugin_stubs.go` in the Go sources has `//go:build … || !cgo`. A cgo build is dynamic: here it needs glibc 2.34. The docker
  image is alpine, so musl: its plugins must be built on musl.
- Reflection: `validate` ignores the `reflect.Type` that `FormatType` returns. A registry that forwards to a helper process gave the
  same errors as the plugin on 5 specs. So B can validate, but it has no real type in the process.
- `validate` checks `default` (error) and `example` (warning) of properties, objects and responses against a registered format. It does not
  check `enum` values. Corrected 2026-12-28: an earlier note said that examples were not checked.

**Ways to have the types in the process.**

- **A2. Plugin builder.** `swagger` writes the module from its own build info and runs `go build -buildmode=plugin`. Needs cgo
  release binaries and images next to the static ones, a C compiler for the user, no Windows.
- **C2. `swagger` builder**, like `xcaddy` for Caddy. The same generated module, but its `main.go` imports the types and `swagger`, and builds
  a new `swagger`. No cgo, Windows works, no version conflict since all is built together. Not tried: needs `main` in an importable package.
  The Go documentation of `plugin` recommends it.

**Round 3 (2026-12-28): prototype of one builder for both, OK** ([`builder_prototype.go.txt`](custom-formats-cases/builder_prototype.go.txt)).

- `swagger build --with <package> -o <file>` builds a new `swagger` with the package linked in; `--plugin` builds a `.so` for
  `--template-plugin`. The same package serves both. It exports `AddFuncs(template.FuncMap)`, `RegisterFormats(strfmt.ExtendedRegistry) error`,
  or both.
- Tested on linux with `jsonpointer` newer in the user module: both load, reject the same bad default with the same errors, write the same
  code, and run a template function. Built from a static `swagger`: 2.6 s. Plugin: 0.9 s. Go build cache warm.
- Windows and macOS binaries compile. Not run.
- A static `swagger` can't load a plugin: `--plugin` stops with an error that suggests a new `swagger`.
- ❌ **Formats registered by a package are not registered in generated code.** The registry holds the validator as a function value, with no
  name to write. The server compiles, then answers 422 `decimal is an invalid type name`. It works once the program calls
  `custom.RegisterFormats(strfmt.Default)`.
- Not tested: running the Windows and macOS binaries, `go install …@latest` as the base of a build (the prototype used `--source`), a cold
  module cache, musl.
- The patch was trimmed on 2026-12-28: the first version also reverted the generator fixes of #3673 and #3678. The trimmed one applies and builds.
- To run it again: apply [`builder_prototype.patch`](custom-formats-cases/builder_prototype.patch) on master 4e9b240b8 (`patch -p1`); user package, specs
  and runtime test in [`builder-example/`](custom-formats-cases/builder-example/).
- Work needed in go-swagger: move the command line of `cmd/swagger` to an importable package, a hook for linked functions and formats,
  `RegisterFormats` in the plugin loader (also with a registry per run, not `strfmt.Default`), the version printed by a custom build
  (`dev` in the prototype), `self-update` must refuse to replace a custom build.

**Open questions.**

- **P2.** ✅ Settled by Q4 (Fred, 2026-12-28): several sources, config first, then plugin or linked package, then builtin. The generated
  constructors must also register the formats without a config entry: today `sku is an invalid type name` at runtime (checked 2026-12-28).
  Their validator has no name to write: any value is valid, unless a config entry sets `validator`. A Go type declared in the `main` package
  of a plugin can't be imported: error.
- **P4.** `swagger validate`: with linked types it works without a config file, since the formats are in the binary.
- **P5.** ✅ Fred, 2026-12-28: an error when the config disagrees with the real type, except for `zero`.
- **P6.** ✅ Fred, 2026-12-28: `swagger build`, and `cmd/swagger/app` for the command line.
- **P7.** ✅ Fred, 2026-12-28: keep `--plugin`, no cgo release.

## Detailed plan of step 5

> 📝 For Fred's review, 2026-12-28. Three PRs of ours, plus #3705. Each one is useful alone.

**What the user gets.** One Go package, with `RegisterFormats(strfmt.ExtendedRegistry) error`, `AddFuncs(template.FuncMap)`, or both. No
`package main`, no `go.mod` to write.

    swagger build --with example.com/shop/custom -o ./swagger-shop            # works everywhere
    swagger build --with example.com/shop/custom --plugin -o custom.so        # needs a swagger built with cgo, no Windows

**PR A. Move the command line** (`refact`, can start now, does not depend on #3705)

1. `cmd/swagger/app` gets `swagger.go`, `completion.go`, `doc*.go`, the `completion/` scripts and the tests. `cmd/swagger` keeps a `main` that
   calls `app.Main()`.
2. Update the path in `hack/completion-scripts`. `.goreleaser.yaml`, `Dockerfile` and the workflows build `./cmd/swagger` and set variables
   of `cmd/swagger/commands`: no change there.
3. Checks: same `--help` for every command, same completion scripts, same man pages, before and after.

**#3705. Plugin half** (author, changes requested)

1. Gives us: registry per run, `RegisterFormats` in the plugin loader, `-p` for `swagger validate`, registration of plugin formats in generated
   constructors.
2. If nothing usable comes by the time PR A is merged, we do it, with credit to the author (D3).

**PR 0. Fixes of #3705** (once merged)

1. Plugin formats go through `formatConfigBuilder`, like the config entries: package names, conflicts, one list for `CustomFormats()`. Models and
   constructors then use the same package name. PR C needs the same path for linked packages.
2. A Go type in the `main` package of the plugin is an error only if no config entry gives the type for generated code.
3. Cleanups: one lookup of `RegisterFormats`, no cache of plugins, temporary directories of the tests.
4. Tests: two packages with the same name, a package named `errors`, config over a type of `main`; the generated code is compiled and run.

**PR B. Compare the config with the real types** (after #3705)

1. Same Go type in the config and in the registry: compare `type`, `underlying`, `ordered` and `multiple_of` with the `GoFormat` that `strfmt`
   deduces. A key that differs is an error with both values. `zero` is not compared.
2. Another Go type in the config: the config wins (Q4), nothing to compare. A diagnostic warns that the spec is validated with the other type.
3. An omitted key: see D1.
4. No check of the methods to write: `Add` and `AddNumber` take a `strfmt.Format` and a `strfmt.NumberFormat`, so the compiler does it.

**PR C, as written (2026-12-29).** Differences with the list below:

- `cmd/swagger/internal/custombuild` builds, `cmd/swagger/internal/linked` holds the linked packages, `app.Main(app.Package{…})`.
  `generator.WithFormats` and `generator.WithTemplateFuncs` are the two options.
- ❌ `replace` does not pin a plugin with `-trimpath`: Go writes the version before the replacement in the file paths, so the package hash
  differs. The generated `go.mod` requires the versions of the binary, and excludes the newer ones that `go mod graph` finds.
- `go build -mod=mod` instead of `go mod tidy`: 1.9 s with a warm cache, 12 s with an empty module cache.
- The compiler checks the signatures; the error adds the expected ones. A package in `internal/` is rejected: Go does not let us import it.
- `self-update` refuses a custom build even with `--force`. `--with-go-run` gives a warning (`cmd.linked-packages`).
- No `flags.json` change: no new `generate` flag.
- Checked by hand: release base through a local module proxy and an empty cache, a commit hash as the base, a custom build that rebuilds itself.
  Not checked: a plugin on musl; running on macOS and Windows (CI does it once pushed).

**PR C. `swagger build`** (after PR A and #3705)

1. Linked packages: `app.Main(app.WithFormats(custom.RegisterFormats), app.WithFuncs(custom.AddFuncs))`. The commands pass them to `GenOpts`
   through two new options of `generator`. No global variable in `generator`, unlike the prototype. A plugin comes on top of a linked package.
2. `swagger validate` uses the linked formats, without a flag (P4).
3. The builder:
   - finds the package with `go list` in the module of the user, not from its path like the prototype: also works for a dependency;
   - checks the signatures of `RegisterFormats` and `AddFuncs`, and names the expected one in the error;
   - `--with` can be repeated;
   - copies the `replace` directives of the user's `go.mod`: Go ignores those of a dependency. Relative paths become absolute;
   - writes its module in a temporary directory, runs `go mod tidy` and `go build` there with `GOWORK=off`. `--keep` leaves the directory;
   - new `swagger`: requires go-swagger at the version of the running binary. A development build has none: `--source <dir>` is then required;
   - `--plugin`: `replace` for each dependency, same toolchain, `-tags`, `-trimpath` and `-race` as the running binary. Error if it has no cgo;
   - errors that name the missing piece: no `go` command, no version, no cgo.
4. `swagger version` prints the go-swagger version and the linked packages. `self-update` stops on a custom build and says to run
   `swagger build` again.
5. A generated `//go:generate` line may use `go run …/cmd/swagger`, which has no linked package: check what a custom build should write.
6. Docs: a page for `swagger build`, the plugin section points to it, usage pages, `flags.json` of the playground [📚]

**Tests** [🏁]

- Unit: the generated `go.mod` and `main.go`, `replace` directives, each error.
- Compile and run, on linux, macOS and Windows: build a `swagger` with a test package, reject a bad `default`, generate a server, send it valid
  and invalid values. The build uses `--source`, so it tests the code of the PR.
- Plugin: linux and macOS with cgo only.
- By hand, once: a cold module cache, `go install …@<commit>` as the base, a plugin on musl.

**Open points, with a recommendation**

- **D1.** ✅ Fred, 2026-12-29: (a). The config omits `ordered`, and the real type has `Cmp`. Today the default is `none`. (a) take the value of the real type; (b) keep the
  default. Recommended: (a), so fewer keys are needed. ❌ The same config then gives different code with an official `swagger` and with a
  custom one: `minimum` is checked by the second only. A diagnostic lists the deduced values.
- **D2.** `app.Main`, `app.WithFormats` and `app.WithFuncs` become a public API, that a user can call from their own `main.go`. Recommended: yes,
  documented as such, and nothing else exported in `app`.
  Fred, 2026-12-29: not sure yet. ✅ Tested: no need to decide now. With the command line in `cmd/swagger/internal/app` and a generated module
  named `github.com/go-swagger/go-swagger/cmd/swagger/custom`, the build works and validates with the linked format. With another module name,
  Go rejects the import. New recommendation: `internal` first, public later if users ask. It changes the package of P6: ask Fred.
- **D3.** ✅ Fred, 2026-12-29: #3705 stalls: we add our commit to it and merge, with the original credits.

## Achievements

- ✅ 2026-12-28: study of step 5: Go plugin, helper process, pinned plugin module, linked build, each one run on a real case ⭐⭐⭐
- ✅ 2026-12-27: `formats:` section merged (#3670), #732 closed ⭐⭐⭐
- ✅ 2026-12-25: #3624 and #3625 reviewed, about 100 specs generated and compiled, some run
- ✅ 2026-12-25: proof that a plugin works with a real registry. `AddFuncs` of a `--template-plugin` can call `strfmt.Default.Add`
  on master today, and spec validation then rejects a bad default ⭐⭐

## Appendix A: concerns and open questions

**Concerns on the drafts**

- ❌ C1. `reflect.Type.Name()` is not always the Go name to write. `strfmt.DurationISO8601` is an alias of a generic type and returns
  `ISODuration[github.com/…DurationStrict]`. A record needs an explicit name for these.
- ❌ C2. Some zero values are not the Go zero: `HexColor("#000000")`, `RGBColor("rgb(0,0,0)")`. Keep overrides for these two.
  The rest can be derived from the kind, which replaces the two hand-written maps of `extended.go`.
- ❌ C3. `validate` draft: `schemaInfoForType` looks at the Go kind before the registry. A `strfmt.DateTime` is a struct, so it
  becomes
  `object` and the registry is never asked. A `strfmt.UUID` becomes a plain string and loses its format. Ask the registry first.
- ❌ C4. `validate` draft: `fileutils.File` is no longer recognized. Keep that case in `validate`: it is not a format.
- ❌ C5. `validate`: `typeValidator.Validate` calls `val.Float()` when the schema type is `number`. This panics on a struct, so a
  registered `decimal.Decimal` needs a guard.
- ❌ C6. `strfmt` draft: `Default` becomes a `*DefaultFormats`. Any user code that assigns another `Registry` to it stops compiling.
- ❌ C9. The Go type of a number format must write a JSON number. A type with `MarshalText` and no `MarshalJSON` writes a string:
  `big.Rat`, `big.Float` and `apd.Decimal` do, and they
  reject a JSON number on read: users must wrap them. `shopspring/decimal` has `MarshalJSON` and writes a string by default. `big.Int` is
  right. `strfmt.Format` only asks for the text methods, so the registration method for numbers should also ask for
  `json.Marshaler` and `json.Unmarshaler`, and document the rule.
- 🔍 C8. `Registry.Validates` takes a string, and a spec number reaches `validate` as a `float64`. The original digits (`1.10`) may be
  lost before a number format sees them.
- 📝 C7. One type may have several formats (`Duration`: `duration`, `duration-human`). The reverse lookup needs a preferred one.

- ✅ C10. Fred, 2026-12-25: `Registry.Add` is for init time only, so it panics if the name or the Go type belongs to a number format.
  `AddNumber` returns an error for the reverse conflict. Done in the draft.
- ✅ C12. Fred, 2026-12-25: the registry only exposes the JSON type of a format. The Go type and its validator do their own checks, e.g.
  no decimals for `int-duration`. `Validates` stays without a syntax check.
- ✅ C13. (fixed 2026-12-26, commit on `feat/schema-registry`) `validate`: formats of parameter and header `items` are never checked, on master too (`items: {type: string, format: date}`
  accepts `nope`). `formatValidator.Applies` reads the format of the parent. The fix rejects specs that pass today: Fred to decide.
- 🔍 C14. `validate`: unknown-format warning. 87 on 761 test specs, 58 of them `dateTime`. go-swagger also maps `char`, `objectid`,
  `ObjectId` and `file`, which `strfmt` does not know, so they get the warning too. `objectid` and `ObjectId` solved in `strfmt` (2026-12-27).
  It loops over `analysis.Spec.AllFormats()` (new: JSON pointer -> type and format; branch `feat/formats-index`, 2026-12-26), so
  `analysis` must be released before `validate`.
- ✅ C15. `analysis`: header enums of `default` responses are indexed since v1.1.0.
- ✅ C16. `validate`: string-based Go types such as `strfmt.UUID` are accepted and checked (2026-12-26, commit on `feat/schema-registry`).
- ✅ C17. `validate`: schemas accept `strfmt.Date`, `strfmt.DateTime` and other structs that write a string (2026-12-26, same branch).
- ✅ C18. `validate`: schemas accept `uuid.UUID` (go1.27) and arrays that write their own text. C13, C16, C17 and C18 are in
  go-openapi/validate#340.
- ✅ C11. (2026-12-27, in the go-swagger draft) go-swagger codegen tests ignore a `replace` of a go-openapi module (`pinnedRequires` in `gentest/testutils.go` skips it), so
  the generated code builds against another `strfmt`. To solve before step 3.

- ✅ C19. (2026-12-27, in the drafts) go-swagger: number formats. A generated client calls a generated server with `bigint` and `bigfloat`
  as path, query, header, array, body property, map, named definition, enum, default and bounds. `big.Int` compiles in the same positions.
  Bounds use `MinimumCmp`/`MaximumCmp`; a fractional bound of an integer is rounded. `multipleOf` is dropped with a warning.
  Unset optional properties are left out with `omitzero`.
- 🔍 C20. Parked as D33 in [go-swagger-defects.md](go-swagger-defects.md): `x-go-type` with the package of `strfmt`.
- ✅ C21. A spec with `type: integer, format: bigint` got `int64`, and gets `strfmt.BigInt`: documented in the v0.39 migration guide
  (source compatibility only: SQL and BSON work with both types).
- ✅ C24. (2026-12-27, released in strfmt v0.29.0 and validate v1.2.0, merged with #3663, agreed with Fred) `multipleOf` on number formats: optional method `IsMultipleOf(factor T) bool`, found
  by reflection like `Cmp`, in `GoFormat.MultipleOf` (type `Divisibility`). `validate.IsMultipleOf[T]`. No method: dropped with a warning.
  - `BigInt` and `BigFloat` implement it exactly, without float64 (4ns and 15ns, no allocation, for usual numbers). With value = d*10^e
    and factor = f*10^g: false if e < g, else d*10^(e-g) mod f == 0, with a modular power.
  - Integer with a decimal factor: the generator reduces it to p/q and uses p (2.5 -> 5, 0.5 -> nothing to check).
  - Rejected: a remainder method (`Mod`, `Rem`): signatures vary, and the result can be huge.
  - Limit, for v2: `spec.Spec` holds bounds, factors and defaults as float64, and spec validation of defaults uses float64.
- ✅ C25. (2026-12-27, released in strfmt v0.29.0 and validate v1.2.0, merged with #3663, decided by Fred) Enums and `uniqueItems` use `Cmp` instead of `reflect.DeepEqual` for the formats
  that have it: `validate.EnumFunc`, `UniqueItemsFunc`, `UniquePointerItemsFunc`, picked by the generator (`resolvedType.CmpFunc`).
  Still `DeepEqual`: arrays of arrays, objects that hold such a number, and values validated without generated code.
- ✅ C26. (2026-12-27, `1fbdf94e3`, merged with #3663) `--validation-constants` in models: each nested bound gets its own
  constant. Before, nested items and tuple elements shared names and could be checked with the wrong bound.
- ✅ C27. (2026-12-27, merged with #3665; empty error location fixed with #3666) Inline bodies: `$ref`
  to a primitive definition as items or map values, and `minProperties`/`maxProperties` of maps.
- 🔍 C22. The spec loader reads numbers as `float64`: a default, bound or enum value of more than 17 digits is rounded. Enums get a
  warning, defaults and bounds do not.
- ✅ C23. (2026-12-27, Fred) `swagger generate` reports an ignored format as an `info` diagnostic, `codegen.unknown-format`, with its
  location and the native Go type used. `swagger validate` keeps the warning.

- ✅ C28. (2026-12-27) A type that is not registered at runtime: the code compiles and rejects every value, in parameters
  (`formats.Parse`) and bodies (`validate.FormatOf`). Generated code must register it (Q15). `GoFormat.Registered` stays unread by
  the generator, and the overlay always sets it to true.
- 📝 C29. Templates pass the format name of the spec to `Parse` and `FormatOf`, not `GoFormat.Format`: aliases need the change.
- ⛔ C30. `go_type: int`: not supported, a wrapper type is required (Fred, 2026-12-27).

**Questions**

- **Q14.** Alias-only entry, `{format: duration, aliases: [timeout]}`. Fred: yes, if the interfaces allow it. ✅ They do, checked:
  - `CodegenRegistry`: the overlay answers `GoFormat("string", "timeout")` with the record of `duration`, `Format: "duration"`. That field
    is documented as the name to pass to `Parse` and `Validates`. Nothing to register, but C29 is needed.
  - `Registry`: `Add` and `AddNumber` take several names for one type. But it gives no access to the validator of an existing format: some
    are private (`isRequestURI`), and one that calls `Validates` on the same registry deadlocks (mutex held during the call).
- **Q15.** Generated registration from the config instead of an `init()` (Fred, 2026-12-27). Works, and third-party types that already
  implement `strfmt.Format` (`google/uuid.UUID`) need no package of the user. Checked on strfmt v0.29.0:
  - `RegisterFormat` takes a `strfmt.Format`: a type with only `NumberFormat` doesn't compile. A type with both is added as a *string*
    format: accepts `1/4`, and panics over `bigint`. Proposed: generate `RegisterNumberFormat`, which calls `AddNumber`.
  - `configure_api.go` is not overwritten, `autoconfigure` only exists with `--implementation-package`, and clients have neither.
    ✅ Fred: in the constructors, `New{Name}API` and the `New` of each client package.
  - ✅ Fred: keep `strfmt.Default`, later calls override. A format already there with the same Go type is kept, so that a second
    constructor does not undo a validator the user replaced.
  - ✅ Fred: optional key `validator`, a func of `package`. Default: always true.
- **Q10.** ✅ Fred, 2026-12-27: a list, and check duplicates over formats and aliases.
- **Q11.** ⛔ `same_as`: replaced by `aliases`.
- **Q12.** ✅ Fred, 2026-12-27: flat keys.
- **Q13.** ✅ Fred, 2026-12-27: one PR for the config, another one later for the plugin.
- **Q4.** Precedence when both exist: config, then plugin, then builtin? ✅ Fred, 2026-12-27: yes, in that order.
- **Q5.** ✅ Settled on master (9808d2c7f): all four are mapped. Was: map `currency`, `country`, `cidr`, `uuid7` by default? Fields change from `string` to a `strfmt` type. Proposed: not in
  v0.39.0;
  the config section lets users opt in.
- **Q6.** Should `Registry` shrink in a `strfmt` v2, once `runtime` v2 no longer depends on it? Proposed: yes, and only there.

- **Q7.** ✅ Fred, 2026-12-25: `Add` and `GetType` stay in `Registry`. Generated servers call `Add` in `RegisterFormat`.
  `DelByName` and `MapStructureHookFunc` have no caller in our repos: drop them or not when reviewing the `strfmt` change.
- **Q8.** ✅ Fred, 2026-12-25: facts go in the `GoFormat` record, `Ordered` included.

## Appendix B: closing comments, to review

**#3624** (✅ closed 2026-12-27, with a reworded comment)

> Thanks: mapping formats from the config file is a good idea, and we'll build #732 on it. I hadn't considered it.
>
> I can't merge this implementation. The test covers two optional model properties and doesn't compile the result. In other places
> the
> generated code doesn't compile: `minimum`, parameter defaults, arrays in query, response headers. A named definition such as
> `Dec: {type: number, format: decimal}` compiles but writes `{}`.
>
> The generator needs one description per format that all templates share, and that is a larger refactoring. I'll do it separately
> and
> credit you for the idea. In future PRs, please compile and run the generated code for parameters, headers and named definitions
> too.

**#3625** (✅ closed 2026-12-27, with a reworded comment)

> Closing along with #3624, which it builds on. The plugin returns the same strings as the config file, so it adds no capability.
> For #972 we want a plugin that registers formats in a `strfmt` registry, so that spec validation can check default values and
> examples.

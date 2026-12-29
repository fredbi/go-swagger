# GenOpts initialization refactor

**Status:** ✅ Complete — all phases landed on `refact/genoptions`, behaviour-neutral (examples regen zero-diff throughout)
**Branch:** `refact/genoptions` (worktree `.worktrees/refact-options`)
**Author:** Fred + Claude
**Last updated:** 2026-06-11

## Outcome

`GenOpts` lifecycle is now `NewGenOpts(...Option) *GenOpts` + `Prepare() error`.
Exported method surface dropped from ~27 to **3** (`Prepare`, `TargetPath`, `SpecPath`).
Shipped commits (oldest → newest):

- `3a0e9c5f` extract behaviour into collaborators (renderer/specAnalyzer/importsBuilder + standalone principal/naming funcs)
- `1d93dc3f` unify GenOpts type across platforms (win/non-win → single decl; LoadPlugin no-op on Windows)
- `3582d3cb` introduce `Prepare` lifecycle (validate → buildMachinery → resolveSections → normalize → loadTemplates)
- `3002356c` flatten `GenOptsCommon` into `GenOpts`
- `705c7eaf` fix config `layout:` to override defaults per-section (latent bug)
- `d9c38d71` `NewGenOpts` + presets + tiny option set; wire entry points & CLI to `Prepare`
- `07e2c8ee` fold harness option construction into one builder step
- `f6648c74` remove `EnsureDefaults`/`CheckOpts` shims; `ensureMachinery`/`validateOpts` test backdoor

Two latent bugs fixed along the way: config partial-layout wholesale-replace, and
`IncludeCLi` being set after section resolution (CLI silently skipped in a test).

Status legend: ✅ done · 🚧 in progress · ⬜ todo · 💭 open question · ⏭️ deferred

---

## 1. Problem statement

`generator.GenOpts` is the load-bearing options object for the whole generator.
Its initialization is spread across **three overlapping lifecycle methods with hidden
ordering contracts**, and it carries ~27 methods spanning unrelated concerns. The result
is a recurring source of bugs.

Root cause: **input-setting and derived-state-building are interleaved.** Machinery is
built before all inputs are known, then later inputs silently fail to propagate.

Concrete failure modes in the current code:

- **`EnsureDefaults()`** (`shared.go:484`) does two unrelated jobs: trivial scalar defaults
  (`DefaultScheme`, `Principal`, mime types) *and* heavyweight machinery construction
  (`LanguageOpts` → `funcMap` → `templates` repo, loading embedded assets). Guarded by
  `defaultsEnsured`; swallows asset-load failure via `fatal()`; force-sets
  `IncludeValidator = true` on every call.
- **`CheckOpts()`** (`shared.go:375`) is misnamed: it *mutates* (absolutizes `Spec`, sets
  `LanguageOpts.FormatOnly` / `SetFormatFunc` / `ExtraInitialisms`) and secretly **requires
  `LanguageOpts != nil`**, so it depends on `EnsureDefaults` having already run.
- **`setTemplates()`** (`genopts_{non,}win.go`) is a third, platform-split init step
  (contrib/dir/plugin loading) — the only one whose failures are legitimately user-caused.
- **The config sandwich** (`config.go:21`):
  ```go
  func (d *LanguageDefinition) ConfigureOpts(opts *GenOpts) error {
      opts.Sections = d.Layout
      return opts.EnsureDefaults()   // no-op: defaultsEnsured already true
  }
  ```
  Config arrives *after* `EnsureDefaults` already built `funcMap`/`templates` from the
  pre-config `LanguageOpts`/`WithExtraInitialisms`. The reconciling `EnsureDefaults()` is
  silently neutered by the guard. This is the latent-bug generator in miniature.

The CLI flow today: `new → apply(CLI) → EnsureDefaults → configureOptsFromConfig →`
*(inside generator entrypoints)* `CheckOpts → setTemplates → analyzeSpec`.

**Why it was never fixed:** the large number of divergent test-specific option layouts
(`opts()`, `testGenOpts()`, `testClientGenOpts()`, inline literals) made any change ripple
painfully. Unifying those is a first-class goal of this refactor, not a side effect.

### Helpful constraints discovered

- The config file maps **only** to `Sections` (`LanguageDefinition.Layout`). Scalar `GenOpts`
  fields have **no `mapstructure` tags** and are never decoded from config. → regrouping or
  re-deriving scalar fields cannot break user config files.
- **No compatibility promise** on this package. It is exported only because it is historically
  used to build the CLI; that exposure is unintended. We may rename/break freely.
- Only **two** `GenOpts` *methods* are reached from templates: `TargetPath` and `SpecPath`
  (verified via `grep` of `{{ with .GenOpts }}` blocks in `configureapi.gotmpl` /
  `autoconfigureapi.gotmpl`). Everything else templates touch on `.GenOpts` is a plain field.
- **`PrincipalIsNullable` is *not* a template dependency of `GenOpts`** (verified). Templates
  read a `PrincipalIsNullable bool` *field* on `GenApp`/`GenOperation`/`GenSecurityScheme`
  (`structs.go:632,692,806`); that field is *fed* by the Go-side `GenOpts.PrincipalIsNullable()`
  (`support.go:544`, `operation.go:458`, and via `gatherSecuritySchemes` at `operation.go:1064`,
  `support.go:252`). The shared name created the illusion of a template binding. → the whole
  principal trio is Go-only.

---

## 2. North star (the one principle)

> **Collect every input first; build derived state exactly once, deterministically.**

That single rule dissolves the ordering-bug class. The fragile sequencing exists only because
machinery is built while inputs are still arriving. If all inputs are known before any derived
state is computed, the order stops mattering.

---

## 3. Target API / lifecycle

```go
opts := generator.NewGenOpts(ForServer(), WithTarget(t), WithSpec(s))  // infallible
opts.ServerPackage = "restapi"                                          // caller sets the rest directly
// ... or, in the CLI: s.apply(opts)
if err := opts.Prepare(); err != nil { return err }                     // fallible, idempotent, once
opts.GenerateServer()                                                   // assumes prepared
```

Two public entry points, replacing the three-method dance + config sandwich.

### Where derived state is built — corrected: in `Prepare`, not `NewGenOpts`

> **Refinement after review.** My first draft had `NewGenOpts` build the machinery
> (`LanguageOpts`/`funcMap`/repo). That is **wrong** given the agreed model where callers
> populate most fields *directly on the struct after construction* (`s.apply(opts)`, or
> `opts.ServerPackage = …`). Machinery-affecting inputs — `WithExtraInitialisms`,
> `WithCustomFormatter` — could then arrive *after* `NewGenOpts` already built `LanguageOpts`
> from stale values: the very bug class we are killing. So **all derived state is built in
> `Prepare`**, the one point where every input is known.

### `NewGenOpts(opts ...Option) *GenOpts` — infallible, no machinery

Creates the struct, applies the (few) options, sets trivial literal scalar defaults
(`DefaultScheme`, mime types, `Principal`, `IncludeValidator`). **Builds no derived state.**
Returns a struct the caller may further populate via exported fields before `Prepare`. No error.

### `Prepare() error` — the single build+validate step, idempotent

The one place all derived state is computed (deterministically, all inputs now known) and
validated. Internal phases, in order:

```go
func (g *GenOpts) Prepare() error {
    if g.prepared { return nil }              // idempotent guard
    if err := g.validate(); err != nil {      // PURE — aggregated errors, mutates nothing
        return err
    }
    g.buildMachinery()                        // LanguageOpts (+ExtraInitialisms/CustomFormatter),
                                              // funcMap, default (embedded) template repo.
                                              // infallible: panics only on embedded-asset corruption.
    if err := g.resolveSections(); err != nil { // defaults + config-file (viper) overrides — fallible
        return err
    }
    if err := g.normalize(); err != nil {     // absolutize Target/Spec, resolve spec path
        return err
    }
    if err := g.loadTemplates(); err != nil { // contrib/dir/plugin — platform-split (§8)
        return err
    }
    g.prepared = true
    return nil
}
```

`validate()` is pure and runs first (no machinery needed for it — it checks `ServerPackage`
isn't absolute, `Target` resolves, `Spec` exists), so a bad-input failure never builds machinery
or mutates anything. `buildMachinery` is the infallible "build derived state exactly once" core.

**Why no separate `Validate()`:** a second public fallible entry point reintroduces exactly the
ordering footgun we are removing. Validation is `Prepare`'s pure first phase. `Prepare` is
*honestly named*, so its normalization/build is documented work, not a surprise side effect
(which is what made `CheckOpts` a bug farm).

---

## 4. Architecture: thin collaborators + minimal forwarders

The ~27 methods move off `GenOpts` into **unexported collaborators**, each holding a
`*GenOpts` back-reference. Only template-reachable names keep a one-line forwarder on `GenOpts`.
Bonus (Fred): this stops these calls — most of them currently ill-positioned inside the model —
from proliferating further.

| Collaborator        | Absorbs (current methods)                                                                                   | Forwarder on `GenOpts`                 |
|---------------------|-------------------------------------------------------------------------------------------------------------|----------------------------------------|
| `renderer`          | `location`, `render`, `write`, `fileName`, `shouldRenderApp`, `shouldRenderOperations`, `renderApplication`, `renderOperationGroup`, `renderOperation`, `renderDefinition` | — (Go-only)                            |
| `pathResolver`      | `TargetPath`, `SpecPath`, `fileName`                                                                         | **`TargetPath`, `SpecPath`** (templates — mandatory) |
| `specAnalyzer`      | `validateAndFlattenSpec`, `analyzeSpec`, `printFlattenOpts`                                                  | — (stays in generator entrypoints, §7) |
| `importsBuilder`    | `defaultImports`, `initImports`                                                                              | — (Go-only)                            |
| principal funcs     | `resolvePrincipal`, `principalIsNullable`, `principalAlias`                                                  | — (Go-only **standalone functions**, not a collaborator) |
| naming funcs        | `titleOrDefault`, `mainNameOrDefault`, `appNameOrDefault`                                                    | — (Go-only standalone functions)       |

Lifecycle methods (`CheckOpts`, `EnsureDefaults`, `setTemplates`) are **removed** (no compat
promise) and their bodies redistributed into `NewGenOpts` / `Prepare` phases.

**Mandatory forwarders: exactly two** (`TargetPath`, `SpecPath`).

**Principal trio → standalone functions (resolved, with correction).** Fred's annotation assumed
`PrincipalIsNullable` was reached widely from templates and so had to stay on `GenOpts`.
Verification (see §1 constraints) shows otherwise: templates read the same-named *field* on the
Gen structs, fed by the Go-side method. So all three —
`principalIsNullable(principal string, customIface bool) bool`,
`principalAlias(...)`, `resolvePrincipal(principal string) (alias, typ, pkg string)` — become
free functions taking the relevant strings as parameters. No collaborator, no forwarders; the
4 Go call sites are updated to call the functions directly. This also stops the pattern from
proliferating back into the model.

---

## 5. Options & presets

### Deviation from the house functional-options pattern (deliberate)

The learned `go-functional-options-pattern` uses an unexported `options` struct +
`optionsWithDefaults`. **We cannot use that here**: `GenOpts` is the exported,
directly-populatable struct — the CLI `apply()` layer and programmatic callers set its fields
directly, and templates read them. So:

- `type Option func(*GenOpts)` operates on `*GenOpts` directly (not an unexported struct).
  Confirmed: since `GenOpts` fields are exported, the `func(*options)` indirection buys nothing.
- Defaults live in `NewGenOpts`'s finalize step and `Prepare`, **not** in an applicator.
- Functional options are an **ergonomic layer on top** of a still-populatable struct, not the
  sole interface. The CLI `apply()` chain keeps setting fields directly and then calls
  `NewGenOpts`/`Prepare` (see §10 — revisit after this pass).

### Presets — the test-zoo unifier

Presets are themselves `Option`s that set a coherent bundle of include-flags + packages:

- `ForServer()` · `ForClient()` · `ForModel()` · `ForMarkdown()` · `ForCli()`

The divergent test helpers collapse into a single canonical builder, parameterized by preset.
Helpers **`Prepare()` internally** so callers get a ready-to-use object:

```go
func testGenOpts(t *testing.T, spec, target string, opts ...Option) *GenOpts {
    t.Helper()
    o := NewGenOpts(append([]Option{ForServer(), WithSpec(spec), WithTarget(target)}, opts...)...)
    require.NoError(t, o.Prepare())
    return o
}
```

`opts()`, `testGenOpts()`, `testClientGenOpts()` and inline literals are replaced by this
(parameterized by preset). Uncommon cases are built inline.

**Rebuild, don't override (directive).** Several table-driven tests today carry their own
`Prepare`-style hook that mutates the *already-built* default opts per row. That re-creates, in
the tests, the exact harness-ordering fragility we are removing from production. The replacement
rule: **a row that needs different options builds a fresh `NewGenOpts(...)`**, rather than
poking fields on a shared, already-prepared instance. Clearer intent, order-independent.

### Option inventory (intentionally tiny)

Per Fred: keep the exported `With*` surface minimal — readability wins from presets, not from
50 single-field setters (which would just bloat the exported API and `./cmd/swagger/...`).

- **Presets:** `ForServer`, `ForClient`, `ForModel`, `ForMarkdown`, `ForCli`.
- **Ubiquitous setters:** `WithSpec`, `WithTarget`, `WithViper` (the viper config; resolved
  fallibly at `Prepare`, §6). `WithTemplatePlugin` only where the field exists (§8).
  (`WithSpec` earns its place — every generate command needs a spec.)

Everything else is set by the caller directly on the exported `GenOpts` fields
(`opts.Principal`, `opts.ServerPackage`, …) before `Prepare`. No `WithPrincipal`/`WithServerPackage`/etc.

---

## 6. Config / `Sections` handling (resolved)

`Sections` resolution is **fallible** (config file overrides may be malformed) and therefore
lives entirely in `Prepare`, never in the infallible `NewGenOpts`:

- `WithViper(cfg *viper.Viper)` stores the raw config source on `GenOpts` — an *input*, known at
  construction (or set later via the exported field, before `Prepare`).
- `Prepare.resolveSections()` computes `Sections`: `DefaultSectionOpts(g)` first (default render
  plan from include-flags/packages), then unmarshal + merge config `Layout`. Unmarshal failure
  surfaces as a `Prepare` error.
- Safe because **`Sections` feed neither `funcMap` nor `LanguageOpts`** — they are a render plan
  consumed only at render time (after `Prepare`). No machinery rebuild needed.

This replaces `configureOptsFromConfig` + `LanguageDefinition.ConfigureOpts` and removes the
neutered double-`EnsureDefaults` call.

---

## 7. Scope boundary: spec analysis stays out (resolved)

`analyzeSpec` / `validateAndFlattenSpec` remain in the **generator entrypoints**
(`newAppGenerator`, `GenerateDefinition`, etc.), not in `Prepare`. The flattened
`*loads.Document` is generation *state*, not option state; folding it into `GenOpts` would
re-blur the input/state separation we are establishing.

`Prepare` guarantees: spec *path* is valid + absolutized, templates loaded, options validated.
The generator still calls `specAnalyzer` to produce the document.

⏭️ **Deferred:** `pathResolver` (`TargetPath`/`SpecPath`) may later move into the spec concern,
since both depend on spec/server-package geometry. Revisit after the core refactor lands — do
not pull it in now.

> **FRED** yes the path resolver (where it should live, how it might fail) is a concern, but let's first isolate the main bricks
> and we'll see clearer which path to take there.
---

## 8. Win / non-win split — relocated to where it matters

Today `GenOpts` itself is platform-split (`genopts_win.go` / `genopts_nonwin.go`) only because
`TemplatePlugin` drives Go-plugin loading, absent on Windows. Fred: that's untidy — the *type*
shouldn't sit behind a build guard.

New arrangement:

- **One unguarded `GenOpts` declaration**, in a shared file, with `TemplatePlugin string` always
  present (it's an inert field on Windows). Drops the `genopts_{win,nonwin}.go` type split.
- The platform divide moves to the **template-loader collaborator**: `loadPlugin(path)` is
  platform-split — real implementation on non-Windows, an **empty no-op** on Windows. So
  `Prepare.loadTemplates()` is shared; only the one `loadPlugin` method has two builds.
- `WithTemplatePlugin` can be an ordinary shared option (sets the field); on Windows the field
  is simply never consumed.

---

## 9. Staged implementation plan

Each phase compiles + passes tests before the next. Verify codegen-affecting phases by
regen-diff against a baseline binary (see memory: `feedback_codegen_change_verification`).

- ⬜ **Phase 0 — Characterization.** Snapshot current behavior: capture a baseline `swagger`
  binary; record regen output for a representative fixture set (server, client, model, cli,
  markdown, contrib/stratoscale, custom template-dir). This is the oracle for later diffs.
- ⬜ **Phase 1 — Collaborators + standalone funcs (pure move, no behavior change).** Extract
  `renderer`, `pathResolver`, `specAnalyzer`, `importsBuilder` as unexported types with
  `*GenOpts` back-refs; keep `TargetPath`/`SpecPath` forwarders. Turn the principal trio
  (`principalIsNullable`, `principalAlias`, `resolvePrincipal`) and the naming helpers into
  **standalone functions**, updating their Go call sites. Lifecycle methods untouched.
  Regen-diff must be **empty**.
- ⬜ **Phase 2 — Win/non-win consolidation.** Collapse `genopts_{win,nonwin}.go` into one
  unguarded `GenOpts` declaration (`TemplatePlugin` always present); move the build guard onto a
  single `loadPlugin` method of the template-loader collaborator (no-op on Windows). Regen-diff
  empty; build both `GOOS=windows` and `linux`.
- ⬜ **Phase 3 — `Prepare` + `buildMachinery`.** Introduce `Prepare`
  (`validate` → `buildMachinery` → `resolveSections` → `normalize` → `loadTemplates`).
  `buildMachinery` carries the old `EnsureDefaults` machinery (incl.
  `WithCustomFormatter`/`WithExtraInitialisms` → `LanguageOpts`); `validate`/`normalize` carry the
  old `CheckOpts` body (split pure vs. mutating); `resolveSections` replaces the config sandwich;
  `loadTemplates` carries `setTemplates`. Keep `EnsureDefaults`/`CheckOpts`/`setTemplates` as thin
  shims delegating into the new phases so existing call sites stay green. Regen-diff empty.
- ⬜ **Phase 4 — `NewGenOpts` + the tiny option set.** Introduce the constructor (struct + options
  + literal scalar defaults, **no machinery**), `Option func(*GenOpts)`, presets
  (`ForServer/Client/Model/Markdown/Cli`), and `WithSpec`/`WithTarget`/`WithViper`
  (+ `WithTemplatePlugin`). Wire the CLI flow to `NewGenOpts → s.apply → Prepare`; drop
  `configureOptsFromConfig`. Regen-diff empty.
- ⬜ **Phase 5 — Test unification.** Replace `opts()`/`testGenOpts()`/`testClientGenOpts()`/inline
  literals across `generator/*_test.go` with the single `NewGenOpts(preset, …)` + `Prepare`
  helper; apply the **rebuild-don't-override** rule to table tests (§5). Bulk of the diff;
  subagent-friendly once the pattern is set.
- ⬜ **Phase 6 — Remove shims.** Delete `EnsureDefaults`, `CheckOpts`, `setTemplates`,
  `LanguageDefinition.ConfigureOpts`. Update remaining call sites. Final regen-diff empty; full
  `go test ./...` + `golangci-lint run`; build both OSes.

---

## 10. Decisions log (was: open questions) — all resolved in review round 1

- ✅ **Option granularity:** tiny set only — presets + `WithSpec`/`WithTarget`/`WithViper`
  (+ `WithTemplatePlugin`). Everything else via exported fields. Avoids ~50 throwaway exported
  funcs. (§5)
- ✅ **Principal trio:** standalone functions, no collaborator, no forwarders — verified that
  templates read the Gen-struct *field*, not the `GenOpts` method. (§1, §4)
- ✅ **Naming helpers:** free functions; proposed names kept. (§4)
- ✅ **`apply()` layer fate:** keep `apply()` (direct field population) for now, behind the small
  option set; revisit after seeing the post-refactor shape before anything more radical. (§9 Ph.4)
- ✅ **Machinery placement:** built in `Prepare`, not `NewGenOpts` (callers set fields after
  construction, so all inputs are known only at `Prepare`). (§3)

## 11. Verification checklist (per codegen-affecting phase)

- [ ] Regen-diff vs. baseline binary is empty (watch the false-green both-empty trap). This is a
  structural refactor — it **should** produce no visible change in regenerated examples.
- [ ] `go test ./...` green (single module).
- [ ] `golangci-lint run` clean; every `//nolint` justified.
- [ ] SPDX headers on new files; DCO sign-off on commits.

---

## 12. Next iteration / deferred follow-ups

This pass deliberately kept `./cmd/swagger` changes minimal — it works but does
**not** yet exploit the new options API. Pick these up in a follow-up:

- ⏭️ **Rework `./cmd/swagger/commands/generate` to leverage functional options.**
  Today each command still has an `apply(opts *GenOpts)` that sets ~30 fields
  one by one, and `NewGenOpts` is used only as a thin wrapper
  (`NewGenOpts(WithViper(cfg))` then `apply`). Instead, build options from the
  flags via presets + `With*` (and add the few options still missing, e.g. a
  flatten-mode / extra-initialisms option mapped from the CLI flags), shrinking
  or removing the per-command `apply()` layer. Goal: the CLI constructs a
  `GenOpts` the same way library users now do.
- ⏭️ **Markdown construction path.** `GenerateMarkdown` is the one caller that
  builds machinery + resolves sections explicitly (to override the section plan
  before generation). If markdown grows more special-casing, fold this into a
  `ForMarkdown`-style construction that injects the doc sections at build time
  so it can go through plain `Prepare`.
- ⏭️ **`pathResolver` relocation.** `TargetPath`/`SpecPath` may move into the
  spec concern later (both depend on spec/server-package geometry) — see §7.

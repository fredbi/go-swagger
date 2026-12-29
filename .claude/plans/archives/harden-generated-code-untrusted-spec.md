> [!NOTE]
> **Archived 2026-12-13** — done, with the follow-up [cli-param-name-and-newline-injection.md](cli-param-name-and-newline-injection.md). No harness subtest is skipped any more, and `docs/doc-site/security.md` covers `x-go-type`. The ⬜ items below were not updated one by one.

# Plan: Harden generated code against untrusted specs

**Branch:** `fix/sanitize-gen-code`
**Status:** 🚧 in progress
**Owner:** Fred (+ Claude)
**Created:** 2026-06-07

Status legend: ⬜ todo · 🚧 in progress · ✅ done · ⏸️ blocked · ❌ dropped

---

## 1. Context

Three external "high severity" reports against `swagger generate` claim arbitrary
code execution from a malicious OpenAPI 2.0 spec:

- **#1 — YAML `!!python/object/apply` → `os.system`.** ❌ **Invalid.** go-swagger
  uses `gopkg.in/yaml.v2` (Go), which has no PyYAML constructor tags. POC
  reproduced locally: **no execution** (spec merely panics on malformed input —
  tracked separately as a robustness nit). Reject.
- **#2 — `x-go-custom-tag` struct-tag breakout.** ✅ **Real.** `g.CustomTag` is
  appended raw and the backtick-safety check ignores it.
- **#3 — `*/` in `summary`/`description` block-comment breakout.** ✅ **Real.**
  `blockcomment` helper exists but is applied inconsistently.

### Corrected threat model (use this in the advisory response)

The generator **does not execute spec content**. The boundary is:

> untrusted spec → generated Go **source** → which the victim must then *choose
> to compile and import/run*, without review.

Same model as "a codegen/compiler faithfully turns hostile input into output you
then build." User-mediated, local, no privilege escalation in the tool. We run
generated servers only in controlled test fixtures (not attacker-influenced
outside a PR). **Severity: Low–Medium (CVSS ~4–5), not High.** #2 is the lowest,
since `x-go-custom-tag` is a *documented raw-Go-injection feature* — the only
defect is that it escapes its intended struct-tag slot.

The honest takeaway we accept: **generated source should be safe to compile even
from a hostile spec.**

---

## 2. The real problem: an unbounded sink surface

Fred's point: if the spec is untrusted, *almost any* field can carry an
injection — descriptions, titles, summaries, examples — and they land in both
`/* */` **and** `//` contexts. Chasing every sink by hand is whack-a-mole.

### Why it is actually bounded (the key insight)

Classify every place a spec string reaches generated source:

| Sink class | Handling today | Injectable? |
|---|---|---|
| **Identifier** contexts from *spec names* | mangled via `pascalize`/`camelize`/`humanize`→`ToHumanNameLower` | ❌ no — output is a valid identifier |
| **Identifier** contexts from *spec-supplied overrides* (`x-go-type` `Type`/explicit `Alias`, `x-go-name`) | **bypass mangling — used raw** | ✅ **yes** |
| **Go string-literal** contexts | `printf "%q"` (151 sites) / `asJSON` | ❌ no — escaped |
| **Import path** (`x-go-type` `Import.Package`) | `%q`-quoted (`golang.go:84`) | ⚠️ syntactically safe, but see capability note below |
| **Comment** contexts (`/* */`, `//`) | `blockcomment` / `comment`(=`padComment`) — **sometimes**, sometimes raw | ✅ **yes** |

So the surface is **free-text in comments** + **spec-supplied identifier
overrides**, not "every spec item." Tractable: fix the sinks + **enforce
behaviorally** rather than statically proving every template.

### Extension sinks: `x-go-custom-tag` vs `x-go-type` (they differ)

**`x-go-custom-tag`** — bounded raw injection into a struct-tag literal
(`structs.go:156`). The backtick-safety check (`:166`) ignores `CustomTag`, so a
backtick escapes the `` `…` `` literal. **Fully containable:** check
`strconv.CanBackquote(completeTag)`; legit tags unchanged, breakout neutralized.
Keep the feature.

**`x-go-type`** — splits into two *different* problems:

1. **Syntactic breakout (fixable, do it).** `externalTypeDefinition.Type` and an
   *explicitly-supplied* `Import.Alias` are emitted **raw** — `Type` into a
   type-reference position, `Alias` into the `import ( … )` block
   (`golang.go:84` renders `%s %q` → alias raw, path quoted). A crafted value
   that keeps the file parseable can close the struct/import block and add a
   top-level `func init(){…}` — same technique as the custom-tag PoC. The derived
   alias *is* mangled (`toAlias`), but the explicit-alias case in the
   `types.go:314` switch bypasses it. **Fix:** validate `Type` and `Alias` as
   well-formed Go (qualified) identifiers and reject otherwise; mangle the
   explicit alias too. `Import.Package` is already `%q`-safe.

2. **Inherent capability (NOT fixable — document).** Even with perfectly valid
   identifiers, the whole *point* of `x-go-type` is to make generated code
   `import` a named package and reference a named type. `import.package:
   github.com/attacker/evil` causes that module's `init()` to run when the
   victim builds/imports the output. You cannot "sanitize" this away without
   removing the feature. → It is a **deliberate power-user foot-gun**; a spec
   that uses `x-go-type` must be as trusted as a Go dependency you add by hand.

> Note: gofmt/goimports rejects *clumsy* injection (invalid Go) but not *valid*
> injection — the PoCs deliberately keep the file parseable. The formatter is
> **not** a safety net.

**`x-go-name`** — empirically confirmed (2026-06-07): the value is a
*spec-supplied identifier override* and is **not uniformly mangled**:
- **Property** `x-go-name` (`model.go:1913`): pascalized downstream → a payload
  collapses to a harmless field name. **Safe.**
- **Parameter** `x-go-name` (`operation.go:650`): `id = goName.(string)` used
  **raw**. The id is pascalized in identifier slots but emitted **raw** in a
  binder `//` comment (`// bind… validates parameter {{ .ID }}`). A newline in
  the value escapes that comment; the crafted `func init(){…}` reached the
  generated source (only gofmt's parse failure on a *desynced* payload aborted
  it — a valid-Go payload would pass). **Vulnerable.**
- Other raw sites to confirm in Phase 3: `types.go:337` (`def = nm` → type name),
  `discriminators.go:38/59` (GoType), `operation.go:316/1313` (response/tag name).

### Architecture: sanitize identifiers at the SOURCE, escape free-text at the SINK

The findings split cleanly into two defensive disciplines:

| Input kind | Safe form | Where to fix |
|---|---|---|
| **Identifier overrides** — `x-go-name`, `x-go-type` `Type`/explicit `Alias` | a single canonical form: a valid Go (qualified) identifier | **at the source** — validate/mangle where the extension is read; reject non-identifiers. One fix neutralizes *all* downstream slots (idents *and* comments). |
| **Free-text** — descriptions, summaries, titles, examples | context-dependent (`*/`-escape in block, newline-reprefix in line, `%q` in literal) | **at the sink** — apply the right escaper per template context. |
| **Raw tag** — `x-go-custom-tag` | inside its struct-tag string | at the sink — `CanBackquote(completeTag)`. |
| **Import path** — `x-go-type` `Import.Package` | `%q`-quoted (already) | syntactic OK; capability documented. |

This is why identifiers are *not* a "big chase": there is one correct form, so a
single source-side guard covers every present and future sink. Only free-text
comments need the unified-helper sweep — bounded, and locked by the verification
harness.

### Confirmed comment sinks (audit — reports undercount)

Block (`/* */`), currently **raw**:
- `server/operation.gotmpl:65` `.Summary` *(reported)*
- `server/builder.gotmpl:130` `.Info.Description` *(reported)*
- `server/autoconfigureapi.gotmpl:98` `.Summary` *(reported)*
- `server/autoconfigureapi.gotmpl:94` `.Description` *(missed)*
- `server/autoconfigureapi.gotmpl:100` `.Description` *(missed)*
- `client/client.gotmpl:58` `.Summary` *(missed — and it's the **client**)*

Line (`//`), currently **raw**:
- `docstring.gotmpl:23` `// Example: {{ print .Example }}` *(missed — multiline example breaks out)*

Tag literal:
- `generator/structs.go:156` `g.CustomTag` appended raw; backtick check at
  `:166` iterates only `tags`, never `completeTag`.

(Most `//` sinks already route through `comment`/`humanize`/`fold` and are safe;
`%q` string contexts are safe. The lists above are the gaps.)

---

## 3. Strategy

Three disciplines, by input kind (see §2 table), locked by one adversarial test:

- **Identifiers (overrides) → at the source.** Validate-and-reject non-identifier
  `x-go-name` / `x-go-type` `Type`/`Alias`. One guard kills every downstream slot.
- **Free-text → at the sink, via unified helpers.** Two marker-owning,
  self-sanitizing helpers (`comment` for `//`, `blockComment` for `/* */`) plus
  `include` to fold conditional bodies through a single choke point. Replaces the
  ~298 ad-hoc sinks. Sanitization can't live at the model layer (same string
  needs `*/`-escape / newline-reprefix / `%q` per context) — it belongs in the
  per-context helper.
- **Raw tag → at the sink.** `strconv.CanBackquote(completeTag)` preserves legit
  `x-go-custom-tag` use, neutralizes breakout.
- **Verification:** one adversarial fixture (written first) generates+builds and
  asserts no injection — turns the "chase" into a CI-enforced invariant.

---

## 4. Phases & tasks

### Phase 0 — Recon & threat model ✅
- ✅ Refute #1 empirically; confirm #2/#3 chains in source.
- ✅ Classify sink surface (identifier / string-literal / comment).
- ✅ Enumerate raw comment sinks beyond the reports.
- ✅ This plan doc.

### Verification harness (cross-cutting, written FIRST — not a phase) 🚧
The acceptance spec for all phases; rides along, doesn't stand alone.
`generator/sanitize_harness_test.go` + `fixtures/codegen/sanitize/*.yaml`.
- ✅ Adversarial fixtures: `x-go-custom-tag`, `x-go-type` (type+alias),
  `x-go-name` (param), and `comments` (info.description + summary).
- ✅ `TestSanitizeGenHarness`: generates model/server, parses output with
  go/ast, asserts no injected top-level `func init` and valid Go. Identifier
  overrides → assert generation rejects; tag → assert contained.
- ✅ Green for Phase 1 vectors (tag contained, x-go-type contained, x-go-name
  rejected). ⏸️ comment subtest `t.Skip`-ped → un-skip in **Phase 2**.
- ⬜ Extend: client generation + `//go:` directive payload assertion (Phase 2).

### Phase 1 — Source-side identifier + tag fixes ✅ (releasable)
- ✅ `generator/structs.go` (`x-go-custom-tag`): include `g.CustomTag` in the
  backtick-safety check → breakout renders as `strconv.Quote` instead of a raw
  literal. Kept the existing per-value loop (no output churn for legit tags).
  Unit + harness tests.
- ✅ `generator/sanitize.go`: `isGoIdentifier` / `isGoQualifiedType` +
  `validateGoIdentifierExtension` / `validateGoTypeExtension`. **validate-and-
  reject** posture. Unit tests in `sanitize_test.go`.
- ✅ `generator/operation.go:650` (`x-go-name` on **parameters**): hard error on
  non-identifier (matches the existing type-check error there).
- ✅ `generator/types.go`: `x-go-type` `Type` + explicit `Alias` validated in
  `hasExternalType` (warn-and-skip, consistent with the decode-error handling);
  `x-go-name`-as-type-name (`knownDefGoType`) warn-and-skip. `Import.Package`
  left `%q`-safe (capability → docs).
- ✅ `x-go-type` syntactic vs capability split — analyzed (§2).
- ✅ Remaining raw `x-go-name` reads audited + guarded via `sanitizeGoNameOverride`
  (warn-and-skip → fall back to mangled default):
  - `discriminators.go:38/59` (GoType) — raw sink, **guarded**. e2e fixture added.
  - `types.go` `knownDefGoType` (type name) — raw sink, **guarded** (refactored to
    the helper).
  - `operation.go:316` (response name) — already `mangler.ToJSONName(...)`d → safe,
    left as-is.
  - `operation.go:1319` (tag name) — already `ManglePackageName`d and legitimately
    accepts non-identifier values (e.g. `nr!nasty` → `nr_bang_nasty`); **not
    guarded** (a guard regressed `packages_mangling` — caught by the suite).
- ✅ Full `go test ./generator/...` passes; no fixture churn. gofmt/vet clean.

**Phase 1 complete.** Sinks closed: `x-go-custom-tag` (contain), `x-go-name`
param (reject), `x-go-name` discriminator/def-type-name (skip), `x-go-type`
type/alias (skip). Lesson logged: only *raw* identifier sinks need a guard;
mangled-downstream sites (tag/response/property) must be left alone.

### Phase 2 — Comment subsystem unification 🚧 (the durable comment fix)
Replaces the ~298 ad-hoc `// {{…}}` + scattered `/* {{…}}` sinks with **two
canonical, marker-owning, self-sanitizing helpers**. Output churn observed
**zero** so far (helpers are no-ops on legit content). Goal is
factorization/harmonization, not only injection protection.

**Step A — helpers (done) ✅** (`internal/funcmaps/golang/funcmap.go`)
- ✅ `lineComment <text>`: normalize `\r\n`/`\r`, trim, emit each line `// <text>`
  — the guaranteed space defeats `//go:`/`//line`/`//nolint` directive injection
  and newline breakout. Empty → nothing. Unit-tested (`comments_test.go`).
- ✅ `blockComment <text>`: emit `/* … */` (inline) or `/*\n…\n*/` (multi-line),
  neutralize every `*/`, trim. Empty → nothing. Unit-tested.
- (old `comment`=padComment / `blockcomment`=escaper kept during transition;
  retire once all sinks migrate.) Naming TBC with Fred.

**Step B — migrate non-conditional sinks 🚧**
- ✅ `server/autoconfigureapi.gotmpl` (3 block sinks) — proven, suite green, no churn.
- ✅ `contrib/stratoscale/server/configureapi.gotmpl` (3 block sinks) — same pattern.
- ⬜ Remaining non-conditional sweep (batched, reviewable):
  - clean block: (none left that are pure single-line non-conditional)
  - **multi-line block openers** (`/*` and `*/` on different lines):
    `client/parameter.gotmpl:68/77`, `client/response.gotmpl:36/301`,
    `server/operation.gotmpl:63` — need block restructure, not 1-line swap.
  - **line sinks (298)**: large mixed set; many already routed through
    `humanize`/`comment`/`fold`. Needs per-template review — most are not
    free-text-injectable, so triage before mechanical rewrite.

**Step C — conditional sinks (deferred → include vs $var decision)**
- `server/responses.gotmpl:56/63/79`, `server/parameter.gotmpl:394`,
  `server/builder.gotmpl:130`, `server/operation.gotmpl` summary/desc block,
  `client/client.gotmpl:58`. These assemble the body with `{{ if }}{{ else }}`.
- Decide **`include` (Helm-style)** vs **`$var` accumulation** after inspecting
  this set (per Fred). `{{/* … */}}` *template* comments (schema.gotmpl,
  schemavalidator.gotmpl) are not output — ignore.

- ⬜ Invariant + meta-lint: no `/*`/`*/`/`//`-adjacent template action outside the
  helpers. Verification harness (skipped `comments.yaml` subtest) un-skips here.
- Stretch: convert all `/* */` doc blocks to `//` → single helper/invariant.
  Defer — round-trip retest cost.

### Phase 3 — Audit adjacent injection classes ⬜ (decide defend vs document)
- ⬜ `default` / `enum` / `example` rendered as literals — confirm all go through
  `%q`/`asJSON`, none raw.
- ⬜ Identifier mangling edge cases (empty/unicode/very long → still valid idents,
  no panic). Fold in the **target-not-a-module panic** (`golang.go:110`,
  mislabeled as the "#1 panic") → graceful error.

### Phase 4 — Docs & disclosure ⬜ (final pass)
- ⬜ `SECURITY.md` remains unchanged - docs (doc site): state specs may be untrusted input; generated code is
  source to review before building. Call out `x-go-type`'s **import capability**
  explicitly — even after the syntactic fix, it can pull in and run an arbitrary
  package on build; a spec using it must be trusted like a hand-added dependency.
  List `x-go-custom-tag` / `x-go-type` as deliberate power-user foot-guns (although readily sanitized to some extent).
- ⬜ Reporter response: reject #1 (empirical); accept #2/#3 as **Low/Medium**
  with corrected framing; note additional sinks fixed beyond those reported.

---

## 5. Out of scope / non-goals
- ❌ Guaranteeing safety against a *fully* adversarial spec across every field.
  We close comment + tag injection and add a regression guard; we do **not**
  promise total safety, and we say so in docs.
- ❌ Model-layer "sanitize once" — wrong because escaping is context-dependent.
- ❌ `UnmarshalStrict` (report #1's suggestion) — unrelated to the actual issue.

## 6. Open questions
- ✅ Comment helpers: unify into `comment` (line) + `blockComment` (block),
  marker-owning + self-sanitizing; `include` for conditional bodies. (resolved)
- ✅ `x-go-name` param handling: validate-and-reject (not mangle). (resolved)
- Adversarial test: keep in the default `generator` suite (it shells out to `go
  build`) vs build-tag it for cost? Lean default — it's the whole point.
- Phase 2 migration size (~298 sinks): all in this branch, or land Phase 1 +
  verification + the §2 confirmed-raw sinks first, then sweep the remainder in a
  follow-up? Lean: land 1 + harness + confirmed sinks; sweep rest as follow-up.

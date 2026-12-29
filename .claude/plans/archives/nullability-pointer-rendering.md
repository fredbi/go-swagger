> [!NOTE]
> **Archived 2026-12-13** — done: the pointer-to-interface fix is in (`IsInterface` + `HasDiscriminator` in `schematype.gotmpl`, #3460). Actions 8 and 9 are shapes A2 and A3 of [codegen-quirks.md](../codegen-quirks.md), left to v2.
> Last revision: 2026-08-12 (rev 4 — IsStream evaluated and rejected: no breakage, and it regresses #1487)

# Nullability & pointer rendering: stop generating broken code

## Summary

The pointer-or-not decision in go-swagger is made in two dialects that disagree on the same schema. Unifying them is a
v2 concern — it would flip every `map[string]*T` and break every user. **This plan does not do that.**

What it does: fix only the cases where the disagreement produces code that **does not compile**. That subset is safe by
construction — nobody can have working code against output that never built. Everything else, including
`IsMapNullOverride`, is left exactly as it is.

Criterion for inclusion: *does the generated code compile and round-trip?* Not: *is the decision principled?*

## Context

Triggered by the #1632 follow-up, which removed a `{{if not .AdditionalProperties.IsNullable}}&{{end}}` guard from three
serializer templates. That fix is correct and complete. Investigating *why* the guard existed surfaced the wider mess.

The two dialects, measured on identical schemas:

| Schema shape | Element | Renders as | Path |
|---|---|---|---|
| `type: object` + addProps (**pure map**) | `$ref` → plain object | `map[string]Href` | Go, `types.go:700` |
| props + addProps (**hybrid**) | `$ref` → plain object | `map[string]*Href` | template, `schematype.gotmpl:5` |
| pure map | `$ref` → discriminated base | `map[string]Pet` | Go |
| hybrid | `$ref` → discriminated base | `map[string]*Pet` ❌ **does not compile** | template |

The pure-map path resolves nullability from the raw `{$ref: ...}` node, which has no `Properties`/`AllOf` of its own, so
`isNullable` returns false and no pointer is emitted. The hybrid path reads a resolved `GenSchema` that *does* carry the
properties, so it emits one. Same input, opposite answers.

Rows 1–2 are a cosmetic inconsistency and an API-breaking change to unify → **v2**.
Row 4 is a compile error → **fix now**.

## Trajectory

> One narrow fix, proven by compilation on a probe corpus and by the existing suite staying byte-identical.
> No refactor, no new abstraction, no `IsMapNullOverride` involvement.

1. ⏳ **Land the #1632 follow-up** (contributor PR + conflict resolution)
2. ⚠️ **Suppress the pointer where the element renders as a Go interface** — the only pointer-decision case that
   produces non-compiling code
3. 📝 **File the adjacent non-pointer breakages separately** — same "must compile" criterion, different fixes
4. ⛔ **Unify the two dialects** — deferred to v2, where breaking expectations is natural
5. ⛔ **Retire `IsMapNullOverride`** — moot under this criterion, leave it alone

## Actions

### 1. Land the #1632 follow-up

1. ✅ Templates fixed, `&` unconditional in the three serializers
2. ✅ Fixture relocated `fixtures/bugs/1632` → `testdata/bugs/1632`, reference repointed, staged as a rename
3. 📝 Ask the contributor to correct the *rationale* in the test comment — "no pointer type may reach this place" is
   backwards. Pointer types are the only thing that reached the guarded branch
4. 📝 Commit, push, merge

### 2. ⚠️ The pointer-to-interface fix

5. 📝 **Add `(not .IsInterface) (not .HasDiscriminator)` to the pointer predicate in `generator/templates/schematype.gotmpl`**
   - Two occurrences in one file: `schemaType` (line 5) and `typeSchemaType` (line 27)
   - Both flags are needed: `IsInterface` covers `any` and external `kind: interface`, `HasDiscriminator` covers base
     types, which are never marked `IsInterface`. See Appendix A1
   - Add a comment in the template stating *why* it is two flags, so it does not read as redundancy
   - Fixes every call site at once — all 15 `map[string]` + `schemaType` sites and the tuple/allOf sites read through
     these two definitions, which is why the fix belongs here and not at the call sites
   - `types.go:700` needs no change: the Go path already suppresses the pointer
6. 📝 **Land the probe corpus under `testdata/`** — base type in every container position (see Appendix A2)
7. 📝 **Regression gate: compile the generated corpus**, don't just render it. The three fixed cases were invisible to a
   render-only check because they produce perfectly well-formed *text*

### 3. 📝 Adjacent breakages — separate issues, same criterion

8. 📝 **Tuple positional item of a base type** — generates `func() *Pet` and `cannot assign to m.P1`. Accessor/naming
   family, not pointer-decision
9. 📝 **Map of array of base type** — generates `m.p7Field undefined`. Receiver/naming family

### Deferred

10. ⛔ **Unify pure-map and hybrid dialects** — v2. Flipping `map[string]*Href` → `map[string]Href` breaks every consumer
11. ⛔ **`IsMapNullOverride` retirement** — 45 refs across 6 files. Does not cause broken code, so out of scope here.
    If a future change makes it moot, that is a welcome side effect, not a goal
12. ⛔ **The 160-reference `IsNullable` sprawl** across 23 template files — v2

## Achievements

### Investigation

1. ✅ **Root-caused the `&` guard** (2026-08-12) ⭐⭐
   - Established the guard was unconditionally broken, not merely broken for pointers: `var toadd T` is always the zero
     value, so the guarded call never had a valid target for any `T`
   - 11 schema shapes generated with baseline vs candidate binaries; the 9 that compile were executed against real
     payloads. 9/9 failed on master with `json: Unmarshal(nil *T)`, 9/9 pass on the branch, 2 controls byte-identical
   - Confirmed `&toadd` is safe at arbitrary pointer depth: `encoding/json` `indirect()` allocates through every level and
     resolves `Unmarshaler` at the correct one. Custom `UnmarshalJSON` runs; JSON `null` still yields a nil element
   - Verified the new test is **non-vacuous**: lifted onto master unchanged, it goes red
2. ✅ **Conflict resolution staged** (2026-08-12) ⭐
   - Fixture moved to `testdata/`, recorded as a 100% rename, single reference repointed, affected tests green
3. ✅ **Isolated the real split — pure map vs hybrid, not interface vs struct** (2026-08-12) ⭐⭐⭐
   - Four-cell probe (pure/hybrid × plain-ref/base-ref) pinned the disagreement to the dialect, not the element type
   - Reframed the whole problem: the interface case is not a separate bug, it is the point where a pre-existing cosmetic
     inconsistency crosses into non-compiling output
4. ✅ **Found and validated the minimal fix** (2026-08-12) ⭐⭐⭐
   - `(not .IsInterface) (not .HasDiscriminator)` — see Appendix A1 for the three candidates rejected on evidence
   - Fixes all pointer-to-interface breakages; collateral across five probe corpora is exactly three files, all
     intended; full `./generator/...` suite green with **no golden expectation touched**
   - First attempt keyed on `HasDiscriminator` alone and was wrong: it treats "has a discriminator" as a proxy for
     "renders as an interface", missing `any` and external `kind: interface`. Corrected after the flag dump in A1

5. ✅ **Applied the fix and swept the whole corpus** (2026-08-12) ⭐⭐⭐
   - Full `./generator/...` suite green
   - Regenerated all **550** `testdata` specs with baseline vs fixed binaries (1856 generated files). Exactly **2**
     specs change: `testdata/bugs/1487/fixture-basetypes.yaml` and `fixture-polymorphism.yaml`
   - All 15 transitions are `*MyBaseType` / `*TrivialBase` → value, i.e. discriminated interfaces. **No working pointer
     was removed anywhere in the corpus.** The external-interface case does not occur in `testdata` at all
   - Breakage strictly decreases, nothing newly broken: polymorphism 8 → 3 broken files, basetypes 7 → 6
   - Bonus repair: the baseline referenced `MyBaseTypeMyObjectResellersItems0` **15 times without ever declaring it**;
     the fixed output declares it
   - ❌ **Caught a false green in my own harness first**: the initial sweep reported 0 deltas because the targets were
     not Go modules, so every one of the 550 generations panicked and produced no files. Re-run with `go.mod` per target
   - ❌ **Coverage hole confirmed**: neither changed fixture is in the golden suite (only `fixture-errors`,
     `fixture-itching`, `fixture-tuple` are). The suite stayed green *because* the corpus does not cover this. Direct
     argument for actions 6 and 7

---

## Appendix

### A1. Why the predicate takes two flags

There is no single flag meaning "renders as a Go interface". There are three ways to get one, and they are not marked
alike. Flag dump on `GenSchema.AdditionalProperties`:

    elem                                       IsNullable  IsInterface  HasDiscriminator  IsMap   renders
    type: object                    (any)      false       true         false             true    map[string]any
    $ref -> {type: object}                     false       true         false             true    map[string]AnyDef
    $ref -> same + x-nullable                  true        true         false             true    map[string]AnyDefNullable
    $ref -> external kind: interface           false       true         false             false   map[string]fred.MyAlternateInterface
    $ref -> external kind+nullable             true        true         false             false   map[string]*fred.MyAlternateInterface
    $ref -> discriminated base                 true        false        true              false   map[string]*Pet
    $ref -> plain object          (control)    true        false        false             false   map[string]*Href

`IsInterface` is true for every genuine interface **except** discriminated base types, which are never marked. Hence the
union. The `any` rows are saved by the pre-existing `not .IsMap` — luck rather than design, but it holds.

Candidates tried and rejected, each built into a real binary and measured against five corpora:

| Flag | Result | Verdict |
|---|---|---|
| `IsBaseType` | Fixes the base-type breakage, **but** silently flipped `map[string]*Href` → `map[string]Href` in an unrelated subtype. True on the addProps node whenever the *containing* schema composes a base type | ❌ API break on working code |
| `IsInterface` alone | Zero collateral, zero fix for base types — never propagated to them | ❌ incomplete |
| `HasDiscriminator` alone | Exact for base types, misses external `kind: interface` | ❌ incomplete |
| `IsInterface` + `HasDiscriminator` | Covers all three interface sources | ✅ |

Also worth recording: `PureRefPlain` reports `IsNullable=true` on the GenSchema yet renders `map[string]Href` — the
pure-map path builds its Go type from a *separate* `resolvedType` and never consults this node. The dual-dialect split,
visible in one line.

### A1b. The one API break, and why it is worth taking

Of the interface sources, only the discriminated one currently **fails to compile** — validation emits `val.Validate()`
against `*Pet`. The external-interface case compiles today, because external types get an empty `Validate()` and nothing
calls a method on the element. Including it in the fix therefore breaks working code:

    F map[string]*fred.MyAlternateInterface   →   F map[string]fred.MyAlternateInterface

Taken anyway, because: a pointer to an interface is not something a consumer meaningfully depends on; the pure-map
dialect already renders exactly `map[string]fred.MyAlternateInterface`, so this *reduces* divergence rather than adding a
third rule; the shape is rare (external type + `kind: interface` + `nullable: true`); and leaving it means knowingly
shipping a trap that fires the moment anything emits a method call on that element.

⚠️ If this is judged too aggressive, the narrow variant — `(not .HasDiscriminator)` only — fixes the compile error with
zero API break, and leaves the trap for v2.

### A1d. ⛔ Why `IsStream` is **not** in the predicate

Streams map to `io.ReadCloser`, which is an interface, so they look like they belong in the rule. They were checked and
deliberately left out.

**First, what is actually generated.** `*io.ReadCloser` is never produced — **0 occurrences across the 1856 swept files**,
before or after the fix. A stream is not nullable in its own right: `resolveFormat` (`types.go:217`) forces
`IsNullable = false` for `format: binary` and `type: file`, and `types.go:167` / `:823` repeat
`if result.IsInterface || result.IsStream { result.IsNullable = false }` on the external-type path. So inline files render
bare:

    AnotherFile              io.ReadCloser          // inline format: binary
    MyFile                   io.ReadCloser          // required binary
    ThisNullableAliasedFile  *AliasedNullableFile   // $ref to a named alias carrying x-nullable

The pointer only ever attaches to a **named definition** that aliases a stream and carries `x-nullable` — with
`type AliasedNullableFile io.ReadCloser` declared separately.

**Why it stays out:**

1. **Nothing breaks.** All four probed stream shapes compile. Files get no `Validate()` emitted, so the mechanism that
   breaks `*Pet` (`val.Validate undefined`) never fires. Out of scope pre-v2.
2. **It regresses #1487.** `moreschemavalidation_fixtures_test.go:3062` asserts
   `ThisNullableAliasedFile *AliasedNullableFile`, and `testdata/bugs/1487/fixture-itching.yaml:183` carries purpose-built
   `aliasedNullableFile` / `aliasedTypeNullableFile` definitions distinguished *only* by `x-nullable` on a file type.

🔍 Open question for v2: `*AliasedNullableFile` **is** a pointer to an interface, structurally identical to the `*Pet`
wart — it merely never breaks, because nothing calls a method on it. Whether the original author intended a
pointer-to-interface or just a way to say "optional file" is not recoverable from the fixture. Worth settling when the
dialects are unified, not before.

Naming: there is no `IsFile` flag. `SwaggerType` is `"file"`; the boolean is `IsStream`.

### A1c. Why not just propagate `IsInterface` onto base types

That is the clean single-flag fix, and it is v2 material: `IsInterface` also drives zero-value initialisation
(`types.go:1131` returns `"nil"`) and validation emission. Flipping it for base types ripples well past the pointer
decision. Two flags here is the honest minimal move — worth a template comment so it does not read as redundancy.

### A2. Probe corpus — base type in every container position

Compile results, identical on master and on the #1632 branch (all pre-existing, none introduced by the `&` fix):

| Case | Shape | Renders | Status |
|---|---|---|---|
| P1 | hybrid, addProps → base | `map[string]*Pet` | ❌ fixed by A1 |
| P5 | tuple, additionalItems → base | `[]*Pet` | ❌ fixed by A1 |
| P9 | allOf + addProps → base | `map[string]*Pet` | ❌ fixed by A1 |
| P6 | tuple, positional item → base | `func() *Pet` | ❌ separate issue (action 8) |
| P7 | pure map of array → base | `map[string][]Pet` | ❌ separate issue (action 9), type is correct |
| P2 | pure map, addProps → base | `map[string]Pet` | ✅ |
| P3 | array items → base | `[]Pet` | ✅ |
| P4 | plain property → base | `Pet` | ✅ |
| P8 | hybrid, addProps → map of base | `map[string]map[string]Pet` | ✅ |

### A3. Risks

1. 🔍 **`HasDiscriminator` is a proxy, not the concept.** It answers "does this schema carry a discriminator", and we are
   using it to mean "does this render as a Go interface". They coincide today. If a future change makes something else
   render as an interface, this predicate will not cover it. Acceptable for a targeted fix; noted so it is not mistaken
   for the principled version, which is v2.
2. 🔍 **Render-only tests cannot catch this class.** The broken output is well-formed Go text. Any future work here needs
   the corpus compiled, not just string-matched — action 7 exists for that reason.
3. ⚠️ **The probe corpus is new coverage, and it will find more.** There are **zero** `map[string]*X` occurrences in
   checked-in generated code today, which is how a ten-year-old nil-pointer bug survived. Expect actions 8 and 9 to grow
   once the corpus lands.

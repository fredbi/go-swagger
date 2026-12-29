> [!NOTE]
> Last revision: 2026-12-24 — A4: a base type composed with allOf (#2413)
> 2026-12-11 — G5, G6: self-validation of parameters (from #2309)
> 2026-08-13 (rev 2 — reframed as v2 acceptance criteria rather than a fix backlog)

# Codegen quirks: the shapes v2 must get right

## Summary

A catalogue of reproduced codegen defects around pointers, interfaces and base types. Its primary purpose is **not** a fix
backlog: it is the **acceptance criteria for v2**. The pointer model is flawed deeply enough that the intended path is a
rethink in v2 rather than incremental repair; this list is what "the rethink worked" has to mean concretely.

A secondary, lower-priority lane exists for urgent pre-v2 fixes, when a defect hurts enough to justify patching the
current model.

Every entry is reproduced, not suspected, and every entry is stated as an **invariant** rather than as expected output —
see below for why that distinction is the whole point.

## Context

Found while fixing the pointer-to-interface bug (#3427). That fix suppressed the `*` when a schema renders as a Go
interface; it removed one family of breakage and deliberately left these behind.

The companion document `nullability-pointer-rendering.md` covers the pointer decision itself and its pre-v2 fix. This one
is the conformance list.

### Why invariants, and not expected output

v2 is expected to change generated output on purpose. That makes the existing style of assertion useless as an
acceptance gate:

- **Golden text assertions do not survive a rewrite.** `assertInCode("map[string]*Href")` will fail under v2 — correctly,
  because v2 chose differently — and tells you nothing about whether v2 is *right*.
- **Properties do survive.** "It compiles", "it round-trips", "nothing is a pointer to an interface", "no type is
  referenced without being declared" are true of any correct implementation, whatever it renders.

So each quirk below is phrased as *what must hold*, not *what must be emitted*. Where the correct answer is genuinely open
(B1: should a hybrid object render `map[string]*Href` or `map[string]Href`?), the invariant is **consistency**, and the
choice is left to v2.

## Trajectory

> The deliverable is an executable conformance suite. The prose below is the specification for it.

1. ⚠️ **Build the conformance harness** [🏁]
   > Implementation-independent: spec in → generate → compile → round-trip → check properties.
   > It must be runnable against v1 and against a v2 candidate without modification.
   1. 📝 Land the reproducer corpus under `testdata`
   2. 📝 Generate, then **compile**, every corpus entry
   3. 📝 Round-trip representative payloads through the generated models
   4. 📝 Assert the global invariants (G1–G4) structurally, not by string match
2. ⚠️ **Global invariants — v2 must satisfy all of them** (G1–G4)
3. 📝 **Per-shape invariants** — group A (currently non-compiling), group B (currently compiling but wrong)
4. 🔍 **Group C** — one entry that is flagged but not reproduced: resolve or delete it
5. ♥️ **Opportunistic pre-v2 fixes** — only where a defect hurts enough to justify patching the old model

## Actions

### 1. ⚠️ Global invariants

These are the acceptance gate. They are cheap to check and they subsume most of the individual entries.

1. 📝 **G1 — everything compiles.** Every spec in the corpus generates a package that builds. Nine models across the two
   1487 fixtures currently fail this.
2. 📝 **G2 — everything round-trips.** For each corpus entry, a representative JSON payload unmarshals into the generated
   model and marshals back equivalently, including `null` values for nullable elements.
3. 📝 **G3 — nothing is a pointer to an interface.** No generated type, field, parameter, accessor or local is `*T` where
   `T` renders as a Go interface. This single property subsumes the `*Pet` family, the external `kind: interface` case,
   and B2. Checkable structurally by walking the generated AST — no string matching.
4. 📝 **G4 — no type is referenced without being declared.** Before #3427, `MyBaseTypeMyObjectResellersItems0` was
   referenced 15 times and never declared, under minimal flattening. G1 catches this today, but it is worth asserting
   separately because it points at a different subsystem (extra-schema emission) than the pointer decision.

* 📝 **G5 — every generated type validates itself, parameters included.** A params struct built by hand (no request)
  passes or fails `Validate` exactly as `BindRequest` does for the same values, at the same error paths. Required
  keeps undefined, null and zero apart: a required integer set to `0` passes, an unset one fails. Today a server
  parameter checks presence on the raw request (`hasKey`, `RequiredString`) and a required parameter is not a pointer,
  the inverse of a required model property; #2309 and PR #2387 hit this (the PR's `validate.Required` rejects `0` and
  `false`). The client sends unvalidated parameters for the same reason. Test cases: #2309, client request validation.
* 📝 **G6 — the "idiomatic" opt-in moves required checks to the raw input, and nothing else changes.** When a
  parameter or property renders as a plain Go type, presence is checked during binding or in
  `UnmarshalValidateJSON`; every other validation (bounds, pattern, enum, items at every depth) gives the same result
  with or without the opt-in. Check with a parity fixture: same inputs, both renderings, same errors.

### 2. ⚠️ Group A — shapes that currently do not compile

5. 📝 **A1. An array alias of a base type is rendered as an interface**

   ```yaml
   trivialSliceAlias:
     type: array
     items:
       $ref: '#/definitions/trivialBase'     # trivialBase carries a discriminator
   ```

   Today: `type TrivialSliceAlias interface { ... }` instead of `[]TrivialBase`. Base-type-ness propagates from the
   element to the alias, so the alias itself becomes the interface, and the validator then emits `len(m)`, `m[i]` and
   value-receiver methods against it:

   ```
   invalid receiver type TrivialSliceAlias (pointer or interface type)
   cannot index m (variable of interface type TrivialSliceAlias)
   ```

   **v2 must:** an array definition whose items are a base type renders as a slice whose element is the interface; the
   alias is never itself the interface. Elements remain indexable and iterable.

   Affected: `trivial_slice_alias`, `trivial_slice_alias_with_validation`, `trivial_with_validation_slice_alias`,
   `trivial_with_validation_slice_alias_with_validation`, `trivial_in_items`, `array_of_base_types`,
   `small_array_of_base_types`.

   **Lead:** map aliases already get this right — `type TrivialMapAlias map[string]TrivialBase`,
   `type MapOfNodes map[string]Node`. The array path is the outlier.

6. 📝 **A2. Tuple positional element of a base type: accessor and field forms disagree**

   ```yaml
   trivialInTuple:
     type: array
     items:
       - type: integer
       - $ref: '#/definitions/trivialBase'
   ```

   The struct is generated with the base-type accessor pattern (`p1Field TrivialBase`, `P1()`, `SetP1()`); the serializer
   and validator address the same element as a plain exported field:

   ```go
   m.P1 = &dataP1              // cannot assign to m.P1
   m.P1.Validate(formats)      // type func() TrivialBase has no field or method Validate
   ```

   **v2 must:** the form used to *declare* a base-type element and the form used to *read* it agree, in every template
   that touches it. Affected: `trivial_in_tuple`, `tuple_of_base_types`.

7. 📝 **A3. Map alias of an array of base types: validator addresses a field on a map receiver**

   ```yaml
   P7:
     type: object
     additionalProperties:
       type: array
       items: { $ref: '#/definitions/Pet' }
   ```

   The declared type is right — `type P7 map[string][]Pet` — but validation emits a field expression on a receiver that
   has no fields: `m.p7Field[i].Validate(formats)` where it should be `m[k][i]`.

   **v2 must:** an element's value expression is derived from the container it actually lives in. Narrowest of the three;
   likely the cheapest to fix pre-v2 if one is wanted.

8. 📝 **A4. A base type composed with `allOf` (#2413)**

   ```yaml
   parentType:
     discriminator: type
     required: [type]
     allOf:
       - $ref: '#/definitions/base'          # plain object
       - type: object
         properties: { parentProp: { type: string }, type: { type: string } }
   childType:
     allOf:
       - $ref: '#/definitions/parentType'
       - type: object
         properties: { childProp: { type: string } }
   ```

   Today (`schemapolymorphic.gotmpl`, unchanged from v0.25.0 to v0.39): the `ParentType` interface embeds the struct
   `Base`; the unexported `parentType` gets accessors only for `.Properties`, empty here, so it does not satisfy its own
   interface; `ChildType` lacks `ParentProp()` and its `Validate` calls `m.Base`, which does not exist. 8 build errors.

   **v2 must:** a base type exposes every property it composes, from `$ref` and inline `allOf` members alike, as
   interface methods; its implementation and every subtype implement them all. No struct is ever embedded in an
   interface. Workaround today: inline the base type's properties, no `allOf` on the discriminated type.

   Fred, 2026-12-24: no ad hoc fix pre-v2; `allOf` gets rewritten as a whole.

### 3. 📝 Group B — currently compiles, still wrong

8. 📝 **B1. Pure-map and hybrid paths disagree on the same schema**

   | definition shape | `$ref` → plain object |
   |---|---|
   | `type: object` + addProps (pure map, Go path `types.go:700`) | `map[string]Href` |
   | properties + addProps (hybrid, template path) | `map[string]*Href` |

   The pure-map path reads nullability off the raw `{$ref: ...}` node, which has no properties of its own, so it emits no
   pointer. The hybrid path reads a resolved `GenSchema` that does.

   **v2 must:** the Go type of an element depends only on the element's schema, never on whether the containing
   definition happens to also have properties. **The invariant is agreement, not a particular answer** — v2 picks which.

9. 📝 **B2. A nullable file alias is a pointer to an interface**

   `type AliasedNullableFile io.ReadCloser` is an interface type, so `*AliasedNullableFile` is the same wart as `*Pet`.
   It survives only because files get no `Validate()` emitted, so nothing calls a method on it. Pinned today by
   `testdata/bugs/1487/fixture-itching.yaml` and `moreschemavalidation_fixtures_test.go:3062`.

   `*io.ReadCloser` itself is never generated — 0 occurrences across 1856 swept files. A stream is not nullable in its own
   right (`resolveFormat`, `types.go:217`); only a named alias carrying `x-nullable` gets the pointer.

   **v2 must:** satisfy G3 here too, and express "this file is optional" without a pointer to an interface. Note this
   deliberately breaks a currently-asserted expectation — that assertion goes away with v2.

10. 📝 **B3. "Renders as a Go interface" is not answerable from one property**

    `IsInterface` is true for `any` and for external types hinted `kind: interface`, but **not** for discriminated base
    types, which are only detectable through `HasDiscriminator`. Hence the two-flag predicate in `schematype.gotmpl`.
    Propagating `IsInterface` onto base types is the clean fix, but it also drives zero-value initialisation
    (`types.go:1131` returns `"nil"`) and validation emission.

    **v2 must:** answer "does this render as a Go interface" from a single authoritative property of the resolved type,
    computed where both the nullability intent and the Go rendering are known.

11. 📝 **B4. `IsMapNullOverride` erases a decision made too early**

    45 references: `schemavalidator.gotmpl` (22), `model.go` (8), `types.go` (5), `model_mapstack.go` (4),
    `server/parameter.gotmpl` (4), `operation.go` (2). Its whole job is to undo a pointer decision already committed to a
    string.

    **v2 must:** have no flag whose purpose is to correct an earlier nullability decision. If something like it survives
    the rethink, the rethink did not happen.

### 4. 🔍 Group C — unverified

12. 🔍 **C1. `IsSuperAlias` may leak a bare ` = ` into a type position**

    `schemaType` renders `{{- if .IsSuperAlias }} = {{ end }}` before the Go type; in a `var toadd {{ template
    "schemaType" ... }}` position that yields `var toadd = SomeType`, which is not valid Go.

    **Status: not reproduced.** The obvious construction — a definition that is a bare `$ref`, used as
    `additionalProperties` — is flattened into a real struct before it reaches the serializer. Either find a spec that
    reaches it, or establish that none can and delete this entry. Do not leave it ambiguous.

### 5. ♥️ Opportunistic pre-v2 fixes

13. ♥️ Group A entries are independent of the pointer model and could be fixed in place if they start hurting. A3 is the
    cheapest, A1 the most valuable (7 models). None of them is a prerequisite for v2 — they are prerequisites for v2
    being *done*.

## Achievements

1. ✅ **Pointer-to-interface fix landed** (2026-08-13, #3427) ⭐⭐⭐
   - Discriminated base types are no longer rendered as pointers, in every container position
   - Removes one full family from this list; reduced the two 1487 fixtures from 8 → 3 and 7 → 6 broken models
   - Repaired G4 incidentally: a type referenced 15 times without being declared
2. ✅ **The two 1487 base-type fixtures are wired into the model validation suite** (2026-08-13) ⭐⭐
   - They were written as exploration fixtures for exactly these defects and had never been registered
   - Assert only the parts that are correct, plus negative assertions on the pointer forms; the group A breakage in those
     same files is deliberately not asserted, since asserting broken output would freeze it

---

## Appendix

### A1. Method

Generate with two binaries, diff, then **compile both sides**. The sweep over all 550 `testdata` specs (1856 generated
files) is what separated real deltas from noise.

Two traps worth repeating, both hit during this investigation:

- **False green.** The first sweep reported "0 deltas across 550 specs". The targets were not Go modules, so every
  generation panicked and produced no files at all. Assert the harness produced output before trusting a clean diff.
- **Harness noise.** The second sweep reported 264 changed specs; 262 differed only in the `module` line of the `go.mod`
  the harness itself had written.

### A2. Corpus status

Reproducers currently live in a scratch directory and must be landed under `testdata` as part of action 1. They cover a
discriminated base type in every container position (property, array items, tuple element, additionalItems, map element,
additionalProperties, allOf, subtype), plus `any`, external `kind: interface`, external `kind: stream`, `format: binary`,
named aliases of each, and `null` payload values.

`testdata/bugs/1487/fixture-basetypes.yaml` and `fixture-polymorphism.yaml` are annotated `BREAKS` / `Issue: broken
codegen` / `BROKEN` by their original author — written as exploration fixtures for these defects, never wired in until
now. Remaining compile failures in them after #3427 are all group A: 3 models in polymorphism (`array_of_base_types`,
`small_array_of_base_types`, `tuple_of_base_types`), 6 in basetypes (`trivial_in_items`, `trivial_in_tuple`, and the four
slice aliases).

### A3. What the current suite cannot tell you

`TestMoreModelValidations` string-matches rendered output. Every group A defect produces well-formed Go text, so all of
them pass through it untouched. Minimal flattening — the **CLI default** — is also largely uncovered; the G4 defect only
manifested there, because under full flatten the anonymous type becomes its own definition file and the bug disappears.

Both limitations are why action 1 is a compile-and-run harness rather than more assertions.

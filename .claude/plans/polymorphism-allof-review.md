> [!NOTE]
> Last revision: 2026-12-28 (evening) — status review against master 36f9180af and branch `fix/polymorphic-round3`.
> M1–M5 are fixed or in the round-3 PR; M6 is half done (#2413 fixed by #3638, D27 stays v2). Open: D37 (#3657, contributor PR #3702), the v2 notes in codegen-quirks.md.
> 2026-12-26 — first draft, for review. Facts checked on master 8790e6a2e.

# Polymorphism and allOf: what v0.x can still fix

## Summary

A review of the 12 open `v2` issues labelled `discriminator` or `allOf`, and of the open defects in
[go-swagger-defects.md](go-swagger-defects.md) and [codegen-quirks.md](codegen-quirks.md), against master 8790e6a2e.
Every item was reproduced and the generated code compiled; runtime claims come from round-trip tests.

The data model does not change in v0.x. But most of what breaks today comes from a few local mechanisms, not from the
model as a whole: a spec mutated while it is walked, a flag copied from an element to its container, one element
declared one way and read another, and allOf members encoded as if each were alone. Those can be fixed with bounded
changes. What remains v2 is the base type composed with `allOf` (A4, D27) and the pointer decisions (B1–B4).

Findings, reduced specs and prototype diffs: [references/polymorphism-allof-review/](references/polymorphism-allof-review/).

## Context

- Stance so far (memory, 2026-12-24): no ad hoc `allOf` or polymorphic template fixes before v2, unless a crash or
  regression forces one. Fred reopened the question on 2026-12-26: which enhancements are still worth doing, and how
  to give the remaining issues clearer instructions.
- Scope rule kept from the triage: v0.x fixes crashes, code that does not compile, nondeterministic output, and wrong
  output with a bounded fix. No change to generated code that works today, unless it was wrong.
- Method: three parallel reviews (discriminator issues, allOf issues, defects), each with a master binary, reduced
  specs, `go build` of the output and `_test.go` round trips. Prototypes were built in scratch copies of the source.
  I rechecked three claims by hand: D7 on a two-definition spec (fails to build 1 run in 8), D33 (base-name payload
  decodes to `{}`), D34 (`--strict-additional-properties` rejects a valid allOf).

## The big picture: six mechanisms

| # | Mechanism | Items | v0.x? | Status (2026-12-28) |
|---|---|---|---|---|
| M1 | The builder writes hoisted `$ref`s into the loaded spec, models are built in map order, and hoisted names may collide | D7, D31 | ✅ fix | ⏳ D7 arrays #3684, maps round 3; model loop sorted; D31 part 2 `aff7078ea` (#3684) |
| M2 | A container copies `IsBaseType` from its element and renders as an interface | A1/D18 (#2198), A3, D35, #1570 | ✅ fix | ✅ #3638 |
| M3 | One element declared in one form and read in another | A2, D32 | ✅ fix | ✅ A2 #3638, D32 #3673 |
| M4 | Polymorphic serializers cover only arrays, known values and declared properties | D33, #1757, #2220, D28, D36 | partly | ⏳ D33 round 3; #2220/D28/D36 #3684; #1757 → #3645 (design, waits) |
| M5 | allOf members are encoded, decoded and checked one by one, without the union of their properties | #1880, D34 (#2269), #1904, #2194, #1276 | partly, Fred to decide | ✅ union of names, #3667; D38 #3681; #1904 warning #3667 (enforcement v2) |
| M6 | A base type is assumed to be a plain struct with `.Properties` | A4 (#2413), D27 | ⛔ v2 | ⏳ A4 fixed by #3638 after all; D27 (#3656) stays v2 |

Plus: D30 (panic on an invalid spec, ✅ #3687), D37 (`testdata/bugs/1767/flatten.yaml`, invalid recursive type, now
#3657 with contributor PR #3702), and the pointer group B1–B4, which stays v2.

The mechanism notes below are the 2026-12-26 analysis, kept as written; line numbers refer to 8790e6a2e.

**M1 — shared mutable spec.** `buildArray` (`model.go:1373`, and `:1170`, `:1360`, `:1568`, `model_mapstack.go:41`)
writes the hoisted `$ref` through a `*SchemaOrArray` shared with the loaded spec. `makeGenDefinitionHierarchy` rebuilds
a base type for each subtype and drops that build's `ExtraSchemas`; `support.go:329` ranges `a.Models` in map order.
When a subtype goes first, the hoisted struct is never declared. Separately, `makeNewType` overwrites a hoisted name
taken by another schema (1277: `blueprintInputs[]` and `blueprint.inputs[]`), and the property order picks the winner.
Prototype (~25 lines): replace the pointer instead of writing through it, sort the model loop, suffix a taken name.
Sweep of 369 specs: only the 1487 fixtures and 1277 change; the outputs are then identical across runs.

**M2 — base-type-ness leaks to containers.** `model.go:1394` copies `IsBaseType` from items to the array, and
`schema.gotmpl:1` renders any `IsBaseType` schema through `schemaPolymorphic`: `type Pets interface`, invalid receiver,
`len(m)` on an interface. Prototype (4 lines) compiles the 7 A1 models (57 errors to 0). A named `[]Base` or
`map[string]Base` then still needs an `UnmarshalJSON` that calls `Unmarshal<Base>` (D35, ~15–25 template lines each):
today it compiles and fails at run time. A3 (`m.p7Field[i]` on a map receiver) is probably the same family; cause not
traced.

**M3 — declared one way, read another.** A2: a tuple element of a base type is a private field with accessors
(`schemabody.gotmpl:48`, `schema.gotmpl:14`), while `tuple.gotmpl` and the validator use `m.P2`. Prototype ~20 lines.
D32: enum helpers of properties nested in an inline allOf are declared one level deep and named by property only.
Bounded route: qualify the helper name with its parent and recurse the declaration walk (30–50 lines, not
prototyped). Hoisting the properties instead changes public types in 6 fixtures: rejected.

**M4 — polymorphic serializers.** `serializers/polymorphic.gotmpl` knows `Unmarshal<Base>` and `Unmarshal<Base>Slice`
only. Gaps:
- D33: a payload whose discriminator is the base name decodes to the unexported struct, which has no
  `UnmarshalJSON`/`MarshalJSON`: fields lost, marshals as `{}`. Silent data loss. Bounded fix.
- #1757: an unknown discriminator value fails the whole payload (422). By design; a template override works today.
- #2220, D28, D36: `additionalProperties` on a base type, a subtype or a member is not filled or written; one variant
  renders Go that does not format (D36, `schema.gotmpl:76-78`). Fixing D36 (3 templates, 10–20 lines) touches no
  working output. Keeping the extra keys is v2.

**M5 — allOf members in isolation.** `serializers/all-of.gotmpl:45-46` hands the whole object to each member and
concatenates the results. Hence:
- #1880: a member with `additionalProperties` keeps the other members' keys: duplicate keys on `MarshalJSON`.
- D34 (#2269): with `--strict-additional-properties`, each member's strict `UnmarshalJSON` rejects the others' keys.
  Every allOf with a `$ref` member fails on valid input, even with no `additionalProperties: false` in the spec.
- #1904, #2194: a member with `required` but no `properties` becomes an `<Name>AllOf<i> any` that checks nothing.
  #2194 can be fixed by moving `required` to the member that declares the property; #1904 (property in a `$ref`
  member, a `string` field) cannot without the pointer rethink: warn instead.
- #1276: member struct tags. The tag extension is v2; the missing `yaml:",inline"` with `--struct-tags yaml` (D38) is
  a template-only fix that changes only output with that flag.

One building block serves #1880, D34 and the #1904 warning: the set of property names declared by all members,
following `$ref` and nested allOf. Fixes then remove other members' keys from a member's map (#1880), check unknown
keys once on the whole object (D34), and warn about `required` names nothing can check (#1904).

**M6 — base type composed with allOf.** `schemapolymorphic.gotmpl:13-22` embeds the `$ref` member's struct in the
interface; accessors range over `.Properties`, empty for an allOf base. A4 (#2413, 8 errors) and D27. Stays v2, as
decided 2026-12-24. Workaround verified: write the base type with plain `properties`, keep `allOf` on subtypes only.

## Trajectory

1. ✅ Fred reviewed this document and took the batches, M5 included (allOf lab, #3667).
2. ⏳ Batch 1 — crashes and nondeterminism (M1, D30): D30, D7 and D31 part 2 done (D7 maps in round 3).
3. ⏳ Batch 2 — base types in containers (M2, A2, D33): M2 and A2 by #3638; D33 (#3639) in the round-3 PR.
4. ✅ Batch 3 — allOf union of names (M5): D34, #1880, #2194 by #3667; D38 by #3681; the #1904 warning by #3667 (`codegen.allof-required`).
5. ⏳ Batch 4 — D32 (#3673), D36 (#3684), A3 (#3638) done; D37 (#3657) waits for contributor PR #3702.
6. ✅ 📚 Issue instructions posted 2026-12-27. #232 was closed in favour of #3639–#3645 instead of retitled; #2276
   closed (go-openapi/analysis#94).
7. 📝 📚 v2 invariants in [codegen-quirks.md](codegen-quirks.md): not done. Its A4 entry is now wrong (fixed by #3638);
   C1 is still there. D25 and D30 are both fixed (#3646), nothing to merge.

## Actions

### Decisions for Fred

1. ✅ **M5, the allOf block.** Decided: the union of names went in with the allOf lab (#3667). It contradicts the 2026-12-24 stance ("no hopping from one partial allOf fix to
   another"). My view: D34 is a plain defect of an opt-in flag (any allOf with `$ref` is unusable with it), so fix it
   whatever we decide; the union of names is one mechanism, not a series of patches, and v2 needs the same
   computation. #1880 and #2194 follow at small cost. Alternative: fix D34 only, and document the rest.
   (2026-12-26 text kept above.)
2. ✅ **Release.** Batches 1–2 went into the v0.39 rounds.
3. ✅ **Name for a colliding hoisted type** (M1): suffix `Alt`, `Alt2`, ... with a `codegen.name-conflict` warning
   (`aff7078ea`); Fred keeps it, 2026-12-28. Original options: the prototype uses `…Items01`, a placeholder. Options: numeric
   suffix (`…Items1`), or a name from the JSON path (`ClusterResponseBlueprintInputsItems0`,
   `ClusterResponseBlueprintBlueprintInputsItems0`).
4. ⏸️ **#1757 lenient mode**: #1757 closed in favour of #3645 (an old client must survive a new subtype: a design
   issue, waits, Fred 2026-12-28). D33 is fixed in round 3, so the precondition holds.

### Batch 1 — crashes and nondeterminism

1. ✅ **D30** (#3646, fixed by #3687) — panic in `NewSliceBranch` (`model.go:582`) when `items` sits on `type: object` (invalid spec, with
   `--skip-validation`). `buildItems` (`model.go:1466`) checks only `Items != nil`. Fix: return an error when `Type`
   is set and is not `array`. 3 lines. Merge D25 into D30.
2. ⏳ **D7 / D31 part 1** (#3642) — arrays fixed by #3684 (`fdf91cb7d`), maps (`newMapStack`) in round 3; the model
   loop is sorted (`support.go`). Original note: stop writing hoisted `$ref`s into the loaded spec (5 sites), sort the model loop
   (`support.go:329`). ~10 lines. Reproducer: Pet (discriminator, array of inline objects) + Cat.
3. ✅ **D31 part 2** (#3647, fixed by `aff7078ea` in #3684; issue to close) — hoisted name collision in `makeNewType`: suffix when the name is taken by a different schema,
   range properties sorted. ~12 lines, needs item 2. `TestAdditionalProperties_Simple` asserts the old mutation.
4. ⛔ **D31 part 3** (1429 with `--with-expand`): invalid spec (6 body parameters); validation rejects it. Document.

### Batch 2 — base types in containers and tuples

1. ✅ **A1 / D18 / #2198** (fixed by #3638) — reset `IsBaseType` for a non-discriminated, non-tuple array; `$ref` property to such an
   array must not append `()` (`model.go:2197`). 4 lines.
2. ✅ **D35** (fixed by #3638, with map properties: #1570 closed) — `UnmarshalJSON` for a named `[]Base` and `map[string]Base` (definitions). Closes #1570 for map
   definitions. A map *property* needs the containing struct to get a polymorphic `UnmarshalJSON`: ~3 files, not
   prototyped, every struct with `map[string]Base` changes. Decide after the definition fix.
3. ✅ **A2** (fixed by #3638; tuple fixture `tuple-of-base-type.yaml`) — tuple elements of a base type: `(not $.IsTuple)` in two conditions, decode with `Unmarshal<Base>`.
   ~20 template lines; two golden assertions change.
4. ⏳ **D33** (#3639) — round 3: the unexported struct of a base or an intermediate type gets `UnmarshalJSON` and
   `MarshalJSON` (`polymorphicImplSerializer`). Found on the way: D63 (deep copy of an intermediate, fixed in round 3),
   D64, D65 (ledger).

### Batch 3 — allOf union of names

1. ✅ **D34 / #2269** (fixed by #3667) — with `--strict-additional-properties`, check unknown keys once against the union; give each
   member only its keys. Only output with the flag changes.
2. ✅ **#1880** (fixed by #3667) — remove the other members' names from a member's map.
3. ✅ **#2194** (fixed by #3667) — move `required` from a member without `properties` to the inline member that declares the name;
   drop the `<Name>AllOf<i> any` type. Breaks code that used that type (it held a copy of the whole object).
4. ✅ **#1904** (open, v2) — warning done by #3667 (`6ba4c7b64`, `codegen.allof-required`); enforcement stays v2,
   see [allof-composition.md](allof-composition.md) appendix. Original note: warn (`codegen.unchecked-required`?) for `required` names declared only in a `$ref` member.
5. ✅ **D38** (#3653, fixed by #3681) — `yaml:",inline"` on embedded members with `--struct-tags yaml`. Independent, template only.

### Batch 4 — smaller no-compile defects

1. ✅ **D32** (#3648, fixed by #3673) — qualify nested enum helper names, recurse the declaration walk. 30–50 lines.
2. ✅ **D36** (#3640, fixed by #3684) — #2220 variant that renders unformattable Go; field name `...Field` vs no suffix. 10–20 lines.
3. ✅ **A3** — builds on master (rechecked 2026-12-28 with a map of arrays of a base type, as a definition and a
   property): fixed by #3638.
4. ⏸️ **D37** (#3657) — contributor PR #3702 (recursive single-`$ref` allOf property), step 5 of the merge stream in
   [go-swagger-defects.md](go-swagger-defects.md).

### Issues: instructions and closures

✅ Posted 2026-12-27. Status on 2026-12-28:

| Issue | Action | Now |
|---|---|---|
| #2276 How to flatten allOf? | Close: answered; merging allOf is an analyzer feature (go-openapi/analysis#94) | ✅ closed |
| #232 Redesign polymorphic model rendering | Retitle as the v2 design issue; list the invariants and link the concrete issues | ✅ closed, superseded by #3639–#3645 (#3644: Go shape, v2) |
| #2198 Array of items with discriminator | v0.x fix (batch 2); workaround: inline `{type: array, items: {$ref}}` | ✅ fixed by #3638 |
| #1570 Maps of discriminated types | v0.x fix for map definitions; workaround: `map[string]json.RawMessage` + `UnmarshalPet` | ✅ fixed by #3638 |
| #1757 Client fails on a new subtype | Document the template override; note the caveat on required properties | ⏸️ closed for #3645 (design) |
| #2220 Base type with additionalProperties | v0.x: D36 only; keeping extra keys is v2 | ✅ closed for #3640, fixed by #3684 (extra keys kept) |
| #2413 Discriminator and allOf | v2; workaround: plain `properties` on the base type | ✅ fixed by #3638 |
| #1276 Struct tags on allOf | v2 for member tags; D38 for yaml | open, v2 (yaml part fixed: #3653) |
| #1880 Duplicate keys | batch 3 or v2 | ✅ fixed by #3667 |
| #1904 allOf required | v2, warning in batch 3; workaround: move the property out of the `$ref` member | open, v2; warning by #3667, enforcement v2 |
| #2194 required ignored | batch 3; workaround: put `required` in the member that declares the property | ✅ fixed by #3667 |
| #2269 additionalProperties false | D34 fix; the reporter's own spec behaves as JSON Schema says | ✅ fixed by #3667 |

### New defect IDs

D33 base-name payload decodes to `{}` · D34 `--strict-additional-properties` rejects every allOf with a `$ref` member ·
D35 named array/map of a base type has no `UnmarshalJSON` · D36 #2220 variant renders unformattable Go · D37 1767
invalid recursive type · D38 no `yaml:",inline"` on allOf members · D39 a map property of a base type leaves its owner
without `HasBaseType`, so the owner has no `UnmarshalJSON` and every payload fails (found by the lab agreement test,
`testdata/codegen/polymorphism/map-of-base-type.yaml`, bug #2821 `Components`). D40 a leaf drops an inherited polymorphic property on decode: `justBaseTypeBody` declares it `json:"-"` (master, two
levels: `Cat` inheriting `friend: $ref Animal`; bug #2821 leaves lose `not`, `properties`, or fail on them) · D41 a leaf
marshals `"{X}AllOf1":null` for an empty anonymous member and `null` for unset inherited arrays (master, bug #2821
`BooleanSchema`; allOf track). D42 x-go-name discriminator. All disclosed as issues on 2026-12-27: see the mapping in go-swagger-defects.md. Next free: D43, shared with go-swagger-defects.md (whose D33 is a different defect).

## Achievements

- ✅ Review and batches accepted (2026-12-26) ⭐⭐: the six mechanisms held up; every v0.x item landed as predicted
  except A4, which #3638 fixed although this review put it on the v2 side.
- ✅ #3638 polymorphic roles (2026-12-27): M2, A2, A3, A4, D35, D39, D40; #232, #1570, #2198, #2413 closed.
- ✅ #3667 allOf composition (2026-12-27): M5 union of names; D34, #1880, #2194, #2269; #3654.
- ✅ #3673 (D32), #3681 (D38), #3684 (D7 arrays; D28/D36 via #3640), #3687 (D30), #3699 (D42, #3643).
- ✅ Round 3, PR #3706, merged 2026-12-28 (`1ceb8fed1`), also D70, D71 and #3657: D33 (#3639), D7 maps (#3642), D48 (#3679), D63.

### Still open from this review

1. ✅ #3647 closed 2026-12-29 (fixed by `aff7078ea`).
2. ✅ The #1904 warning: `codegen.allof-required`, #3667 (checked on the #1904 spec, 2026-12-28).
3. 📝 📚 [codegen-quirks.md](codegen-quirks.md): drop or rewrite A4 (fixed), add the M4–M6 invariants, C1.
4. ✅ D37 (#3657) fixed by #3706 (cases from contributor PR #3702); #3645 and #3644 (design); D27 (#3656, v2).

## Appendix: not verified

- ~~A3 cause; the D28, D32, D33 and #1570 map-property fixes (estimates).~~ All fixed since; A3 never traced.
- Server and client sweeps with the batch 2 prototypes (models only, plus reduced specs).
- Whether mongo `bson` also needs `,inline` (D38).
- Sweeps cover `testdata` (369 specs) only.

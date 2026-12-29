> [!NOTE]
> Last revision: 2026-12-27 — merged as PR #3667 (25a7be15b). #2862, #1880, #2194, #2269 closed by the merge;
> #3654 closed. Left: 🔍 items below and the v2 list.

# allOf composition: what v0.x can fix

## Summary

The open `allOf` issues labelled `v2` (#1276, #1880, #1904, #2194, #2269, #2276), plus #2862, rechecked on master after
#3638: every issue behaves as on 8790e6a2e.

The generator builds, decodes, encodes and validates each allOf member on its own, and guesses the shape of the
composite from a few keys. Nothing records what kind each member is. Same remedy as for polymorphism in #3638: classify
each member once (its **kind**), then let the lift decision, the struct body, the serializer and the validator read
the kind.

We iterate in a lab branch. If we meet stronger resistance or unexpected edge cases, the rest of the sweep goes to v2,
and what we learned becomes v2 acceptance criteria.

## Context

- Agreed with Fred (2026-12-27):
  - classify each allOf member by kind, so the lift decision stops guessing;
  - a member with only extensions (other than `x-go-type`) is inlined into the composite, never mapped as `any`;
  - a member with only validations (no `type`, `properties`, `$ref`, `allOf`, `additionalProperties`) is inlined;
  - a member that `$ref`s a polymorphic type is already handled by #3638 (checked below).
- The polymorphism line ([polymorphic-roles.md](polymorphic-roles.md)) put required-only and extension-only members on
  the v2 side **for polymorphic hierarchies**. Plain compositions have no interface and no factory: this plan takes
  them in v0.x.
- v0.x scope rule: crashes, code that does not build, silent wrong output with a bounded fix.
- Earlier per-issue findings: [references/polymorphism-allof-review/allof-issues.md](references/polymorphism-allof-review/allof-issues.md).
- Probes: `/home/fred/tmp/claude-1000/s/894382111625/scratchpad/allof-kinds.V1KF` (`kinds.yml`, `two.yml`, `alias.yml`,
  `ext.yml`); issue reruns in `/home/fred/tmp/claude-1000/s/894382111625/scratchpad/allof-recheck.TplT`.

## Member kinds on master (probed 2026-12-27)

| Kind | Detected by | Master renders | Should render |
|---|---|---|---|
| named struct | `$ref` to an object without discriminator | embedded type ✅ | same |
| base type | `$ref` to a discriminated object | subtype (#3638) ✅ | same |
| polymorphic leaf | `$ref` to a subtype without its own discriminator | composition of the leaf ✅ (decodes `petType: "Dog"` only) | same: an intermediate needs its own `discriminator` |
| named primitive | `$ref` to a non-object | **empty struct** with 2 members | the composite is that primitive (lift) |
| inline struct | `properties` | fields of the composite ✅ | same |
| inline map | `additionalProperties` on an inline member | field `AO<i>`, **never filled** (#1880) | filled with the keys outside the union |
| external | `x-go-type` | **lost** without `type: object` (#2862) | embedded external type |
| nested allOf | `allOf` | new type `<Name>AllOf<i>` ✅ | same |
| annotation-only | only `description`, `title`, `x-nullable`, other `x-*`, `example`... | **empty struct** with 2 members; `<Name>AllOf<i> any` with 3+ | inlined into the composite |
| validation-only | only `required`, `maxLength`, `minProperties`, `enum`... | **empty struct** or `any` with 2 members; `any` with 3+ (#2194) | inlined; `required` moves to the member that declares the name |
| array, tuple | `type: array`, `items` | warning `CodeAllOfConflict` | unchanged (not serializable) |

Not allOf defects, checked: an `x-go-type` member needs `hints: {noValidation: true}` unless the type has `Validate`.
A property with the same `x-go-type` fails the same way (documented).

### The lift defect is wider than #2862 (❌ silent data loss)

`liftSpecialAllOf` counts a member as a schema only if it has `type`, `properties`, `$ref` or `allOf`. With exactly one
such member, it replaces the composite by that member. Traced 2026-12-27: the lift itself works (`TDescription` resolves
to `GoType=Named`), but it runs after `shortCircuitNamedRef`, which turns a `$ref` definition into `struct { Named }`.
A lifted definition never reaches it and renders `struct {}`. A property is fine: it renders as the `$ref`. When the one
member is an inline object, the lift empties the schema (`any`). The lift also drops the composite's own properties
(testdata/bugs/1042 `B`: `struct {}`). Observed with 2 members:

| Spec | Result |
|---|---|
| `[$ref Named, {description: ...}]` | `type TDescription struct {}`: `{"a":"x"}` round-trips as `{}` |
| `[$ref Named, {x-nullable: true}]` | `struct {}` |
| `[$ref Named, {x-go-custom-tag: ...}]` | `struct {}` |
| `[$ref Named, {required: [a]}]` | `struct {}` |
| `[$ref Short, {maxLength: 3}]` | `struct {}` |
| `[{type: object, properties: {b}}, {required: [b]}]` | `type TInlineRequired any` |
| `[$ref Named, {x-go-type: ...}]` | `struct {}` (#2862) |

The specs pass `swagger validate`. Same output from master, 8790e6a2e, 4b6d2a223 and v0.33.1: old, not a #3638
regression. The same form on a **property** works (`liftSingleRefAllOfChildren`): `described: *Named`.

`[$ref Named, {description}]` is a common way to document a `$ref`, so this is the most urgent item in the plan.

## The cause, by mechanism

| # | Mechanism | Issues |
|---|---|---|
| C4 | `liftSpecialAllOf` guesses from 4 keys and can lift an empty schema | #2862, the table above |
| C3 | `required` applies only to properties of its own member; a `required`-only member becomes `any` | #2194, #1904 |
| C1 | Members decoded on the whole object, encoded separately and concatenated | #1880, #1904, #2194, #3654 (D41) |
| C2 | Strict decoding per member, never on the composite | #2269 |
| C5 | No way to tag an embedded member | #1276 |

## Trajectory

1. ✅ Member kinds (lab, 70cb90510):
   - classify each member once, before `liftSpecialAllOf` and `buildAllOf`;
   - inline annotation-only and validation-only members into the composite schema;
   - lift only from a real candidate (C4): fixes the empty structs and #2862.
2. ✅ (done with step 1) `required` from a validation-only member moves to the inline member that declares the name (C3, #2194). Names
   declared in a `$ref` member: warning (#1904).
3. ✅ Composition record: the union of property names, with the declaring member.
   - ✅ C1 for map members (#1880), step 2, a80b3e88a;
   - ✅ C2 under `--strict-additional-properties` (#2269), step 3, bd075767e.
4. ⛔ v2: #1276 (member tags need a new extension), #1904 enforcement (appendix), #2276 (analyzer), overlapping or
   conflicting property definitions.

Checkpoint after each step: regen-diff against `swagger-merged` on the fixtures and examples. A step that changes
output outside its target forms is a signal to stop and reassess.

## Actions

### Step 1: member kinds ✅ (lab, 70cb90510)

Done, see Achievements. Left over from step 1:

1. ✅ **Typeless `{minProperties: 1}` member** stays a map member (`AO<i>`), as `wantsMap` decides. Decided by Fred
   (2026-12-27): a typeless schema could also be an array that passes the validation, but implicit oneOf and multiple
   types are v2. v0.x picks one type, hinted by the validation (`minProperties` → object → map).
2. ✅ **`[$ref Short, {maxLength: 3}]`** renders `type TShortMax = Short`; the validation is dropped (v2). The warning
   now reads `validation maxLength (value: 3) next to $ref "#/definitions/Short" is not supported: skipped`
   (`guardRefValidations`), and an inlined member is no longer resolved alone (it emitted "does not fit type [object]").
3. 🔍 `enum.go` `locate("allOf", i)` uses the `GenSchema` position: a diagnostic pointer can be off by the number of
   inlined members in front. Cosmetic.

### Step 2: map members ✅ (lab, a80b3e88a)

Done, see Achievements. Left over:

1. 📝 **#3654**: `"BooleanSchemaAllOf1":null` is gone since step 1. `"enum":null` is the default for every optional
   array (`setIsEmptyOmitted`: no omitempty on arrays; a plain object writes `{"enum":null}` too; `x-omitempty: true`
   removes it). Not specific to subtypes. Proposal: close #3654 when the lab merges, with that explanation; the array
   default goes to the v2 invariants (codegen-quirks).
2. 🔍 An external member (`x-go-type`) declares unknown keys: a map member next to it keeps the external type's keys.
3. 🔍 A polymorphic member decoded by `Unmarshal<Base>` is not filtered (v2 line).

### Step 3: strict compositions ✅ (lab, bd075767e)

Done, see Achievements. Left over:

1. 🔍 A composition with a map or an `x-go-type` member gets no strict check (keys unknown or all accepted).
2. 🔍 An inline object member decodes into a plain struct: it ignores unknown keys, so it needs no filter; fine today.

### Decisions

1. ✅ **#2269, explicit `additionalProperties: false`** (Fred, 2026-12-27): the generated code applies the union rule
   (`unevaluatedProperties: false` behaviour), with a warning `codegen.allof-additional-properties` on each explicit
   `false`, since JSON Schema draft 4 makes such a composition accept only `{}`. The strict check fails in
   `UnmarshalJSON`, so a server returns a 400 parse error before `Validate`.
2. ✅ (agreed, applied in step 1) **A 3+ member composite whose extra member becomes `<Name>AllOf<i> any` today.** Inlining it removes an exported
   type and an embedded field: an API change. It only ever held a copy of the whole object, and it duplicates keys on
   `MarshalJSON`. Proposal: accept the change and list it in the release notes.

### Issues (posted 2026-12-27)

1. ✅ #2862: `bug` + `allOf`, `v2` dropped, comment (Broken2 fixed by #3667, Broken1 as designed, noValidation hint).
2. ✅ #1880, #2194, #2269: `v2` dropped; #3667 closes them with #2862.
3. ✅ #2276: comment, closed as not planned (go-openapi/analysis#94).
4. ✅ #1276: comment (yaml part is #3653; member tags stay v2).
5. ✅ #3654: comment posted (first key fixed by #3667, `"enum":null` is the array default, `x-omitempty: true`).
   Closed after the merge.
6. ⛔ New issue for the empty-struct lift: not needed, #3667 ships the fix.

## Achievements

### Step 1: member kinds (2026-12-27, 70cb90510) ⭐⭐

- `generator/model_allof.go`: `allOfMemberKind` (ref, external, nested, object, typed, annotation, validation),
  `classifyAllOfMember`, `inlineAllOfMembers`, `fillAnnotations`, `routeRequired`, `builtAllOfMembers`,
  `liftedAllOfMember`, `withoutAllOf`.
- `makeGenSchema`: inline first; lift before `shortCircuitNamedRef`, so a lifted definition renders like a `$ref`
  definition (`struct { Named }`, or an alias for a primitive).
- `buildAllOf` skips inlined members; `makeSubTypeHierarchy` and `makeRootHierarchy` map positions through
  `builtAllOfMembers`. `<Name>AllOf<i>` and `AO<i>` keep their spec index.
- Rules as agreed: composite wins; warnings for validation and extension conflicts (`codegen.allof-conflict`), none for
  description/title; `required` moves to the composite or the inline member that declares the name, else
  `codegen.allof-required`. A member is a map when `wantsMap` says so (keeps `--with-object-as-map` and x-go-map).
  When every member is inlined, the schema renders without its allOf (`{type: object}` → `any`).
- Tests: `model_allof_test.go` (classification, fill, inline + diagnostics, spec not mutated); fixture
  `testdata/bugs/2862` with a runtime program in `TestGenerateAndTest` (fails to compile on master output). Two
  expectation updates in `moreschemavalidation_fixtures_test.go` (expanded 844 variations: `any` members gone).
- Regen-diff on the 65 specs with allOf, default / `--with-expand` / `--with-object-as-map` (3859 files each side):
  5 specs change, all intended. Fixes found: 1042 `B` (own properties and `A` were dropped), 2161 (VeloCloud:
  `[$ref, {required: [...]}]` rendered `struct {}`), 2821 and 1450 subtypes lose their `AllOf<i> any` member. All
  changed outputs build, except `--with-expand` on 2161, which fails on master too (350 → 419 errors, same families:
  types that were `any` now carry the known expand + polymorphism breakage).

### Step 2: map members (2026-12-27, a80b3e88a) ⭐⭐

- `markKeyCapturingMembers` (called by `buildAllOf` on the members as written in the spec): JSON names declared by
  each member (`collectDeclaredKeys`, following `$ref` and `allOf`) and whether it keeps unknown keys
  (`capturesKeys`: `additionalProperties`, `wantsMap`, or a `$ref` to such a schema).
- New `GenSchema` fields on members: `CapturesKeys`, `SiblingKeys`, `OwnKeysOnly`, `OwnKeys`. The first member that
  keeps keys gets every key the composite and the other members do not declare; later ones get only their own keys.
  An inline object member after it needs no filter. No filter when no other member declares a key.
- `serializers/all-of.gotmpl`: `UnmarshalJSON` decodes `raw` once into `map[string]json.RawMessage` and hands each
  capturing member its keys (`allOfMemberKeys`); an inline member with properties fills its map (the old
  `// TODO: AdditionalProperties`); `MarshalJSON` writes that map. Keys are quoted with `%q`.
- Fixes: #1880 (key written twice); inline map members lost unknown keys; a typed map member (`map[string]int64`)
  rejected every valid object with a string sibling property (`cannot unmarshal string into ... int64`), named or
  inline.
- Tests: fixture `testdata/bugs/1880` with a program that fails on a duplicate key (every subtest fails on step 1);
  `TestMarkKeyCapturingMembers`.
- Regen-diff step 1 → step 2, 269 specs (+ expand and object-as-map for the allOf ones): 8 specs change (bitbucket,
  2444, 1450, 2161, 2821, 2862, 844 under some modes), all filters with non-empty key lists; builds unchanged.

### Step 3: strict compositions (2026-12-27, bd075767e) ⭐⭐

- `markMemberKeys` replaces `markKeyCapturingMembers`; it computes `allOfKeys` once, then `markCapturingMembers`
  (step 2) and, with the flag, `markStrictMembers`.
- New `GenSchema` fields `StrictAllOf`, `DeclaredKeys`: the composite rejects keys outside the union with
  `json: unknown field %q`. `$ref` and nested members get `OwnKeysOnly`, so their own strict `UnmarshalJSON` sees only
  their keys. No composite check with a map or external member.
- `warnStrictAllOf`: one warning per explicit `additionalProperties: false`, on the composite or on a member (after
  `$ref`), only when the composite checks keys.
- Docs: `extensible.md` (flag in an allOf, the JSON Schema difference), `mapping.md` (the duplicate-key limit is
  gone), `json-schema-support.md` (allOf row: merged members, `required` routing).
- Tests: fixture `testdata/bugs/2269` (built with the flag) whose program fails every subtest on step 2;
  `TestMarkStrictMembers`.
- Regen-diff step 2 → step 3, 4 modes (new: strict): outside strict mode only a template comment changes; 31 specs
  change under strict, builds unchanged (1767 and enum-types fail on both). docker `HostConfig` rejected every valid
  body under the flag (`unknown field "Binds"`) and decodes now.

## Appendix: #1904 enforcement in v0.x?

`Base.Opt` is a `string`, so the composite cannot tell a missing `opt` from `""`. Two v0.x routes, neither clean:

- check presence in the composite's `UnmarshalJSON` and return a `Required` error there: the server reports a parse
  error, not a validation error, and `Validate` on a value built in Go checks nothing;
- record presence in an unexported field during `UnmarshalJSON` and check it in `Validate`: a value built in Go has no
  record, so `Validate` falls back to a zero-value check.

Both add state that v2 should design once. Proposal: a warning in v0.x, enforcement in v2.

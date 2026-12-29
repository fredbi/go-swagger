> [!NOTE]
> Last revision: 2026-12-29 — steps 1 (`4facf1299`), 2 D64 (`d8b969ce6`) 3 D74 (`e5afa8423`) and 4 D73 (`4dd0263e8`) committed; next: step 5, the sweep as a repo test. Branch `fix/polymorphic-round4` (D65 `094b1cae3`,
> D72 `8b3a96123`, not pushed). Nothing coded yet.

# Undeclared keys: one model for maps, strict and drop

## Summary

A JSON object decoded into a composed type (an allOf, a subtype, an intermediate type) may carry keys that no type of
the composition declares. Three things can happen to such a key: a map keeps it, `--strict-additional-properties`
rejects it, or the decoder drops it. Two models decide this today, each for half of the types, and the gaps give three
silent defects: D64 (the root's map is lost below an intermediate type), D73 (a map next to an allOf swallows the
members) and D74 (strict does nothing in a polymorphic hierarchy).

The plan: one model, `GenSchema.UndeclaredKeys`, built by one function for every composed type, rendered by one
template block. Then D64, D73 and D74 become three small changes to who owns the keys.

## Context

The sweep (2026-12-29, 156 cases, oracle `docs/doc-site/use-cases/codegen/models/extensible.md`) is in the scratchpad:
`apsweep/tools/gen.py` writes one spec and one test program per position, `run.sh` runs 3 modes, `oracle.py` compares.
After D72, 30 cases differ, all in these three defects. The ledger entries hold the reduced specs.

What exists:

- **Plain allOf** (`model_allof.go`, PR #3667). `markMemberKeys` computes the keys each member declares
  (`collectDeclaredKeys`). `markCapturingMembers` gives the keys that no member declares to the first member with a map
  (`CapturesKeys`, `SiblingKeys`); the next maps get only their own keys (`OwnKeysOnly`, `OwnKeys`). Under strict,
  `markStrictMembers` sets `StrictAllOf` and `DeclaredKeys`, and `all-of.gotmpl` returns `json: unknown field` for a key
  outside `DeclaredKeys`. No check when a member has a map or is external.
- **Subtypes** (`model.go`, `extraKeysOf`). `GenExtraKeys{Field, Value, Declared}` names the map that keeps the keys
  no type of the hierarchy declares: the subtype's map, else its first inline member's map, else the base's map.
  `sub-type.gotmpl` fills it. Nil when there is no map: the keys are dropped, strict or not (D74).
- **Intermediate types** (`parentDefinition`). An intermediate passes its `ChainProperties` to its leaves and drops its
  `AllOf`, which held the root and its map. `extraKeysOf` then finds no map (D64). The intermediate's own value decodes
  through the unexported struct of #3639 (`polymorphicImplSerializer`), which has no map either.
- **A map next to an allOf** (`T: {allOf: [...], additionalProperties: X}`). `serializers/schema.gotmpl` picks
  `additionalProperties` before `allOf` because `IsAdditionalProperties` is set: the map serializer ignores the members
  (D73).

Both models compute the same thing, the declared keys of a composition, and answer the same question.

## Trajectory

1. ✅ **One model** — rename `GenExtraKeys` to `GenUndeclaredKeys`: `Declared` (the JSON names of every type of the
   composition), and one owner: `Field` and `Value` for a map, or `Reject` under strict. Nil means drop.
   `StrictAllOf` and `DeclaredKeys` become `UndeclaredKeys{Reject: true}`. One function, `undeclaredKeysOf`, builds it
   for plain allOf, subtypes, intermediate types and base types. One template, `undeclaredKeys`, renders it in
   `all-of.gotmpl`, `sub-type.gotmpl` and the base's unexported struct. Regenerated output must not change.
2. ✅ **D64** — the chain carries the root's map: `parentDefinition` keeps the nearest ancestor's map next to
   `ChainProperties`, so the intermediate and its leaves find an owner. The intermediate's unexported struct gets the map.
3. ✅ **D74** — under strict, a polymorphic type with no map owner rejects: `Reject` for the base's unexported struct,
   intermediates, leaves, and subtypes with their own `false`. A base held by a property decodes through its factory,
   so it follows.
4. ✅ **D73** — a map next to an allOf owns the undeclared keys of the composition, as a subtype's map does:
   `serializers/schema.gotmpl` sends the type to the allOf serializer, the member maps get `OwnKeysOnly`. The field
   keeps the name `MapField` gives it today (`T`).
5. 📝 🏁 **Tests** — the sweep moves into the repo as a generator test, oracle included; one fixture per defect;
   regen-diff in 4 modes; Go 1.26.
6. 📝 📚 **Docs** — `extensible.md`: strict in a polymorphic hierarchy, a map next to an allOf, the D65 rename.

## Actions

1. ✅ Step 1, no behaviour change: model, function, template; regen-diff must be empty in default, objmap, strict and
   deep copy. One commit (`refact`).
2. 📝 Steps 2–4, one commit each, each with its fixture and the sweep cases it fixes. Order D64, D74, D73: D74 needs the
   owners that D64 adds; D73 touches plain allOf only.
3. 📝 Step 5 lands with step 4, when the sweep has no difference left; the doc in the same commit as the behaviour it
   describes.

### Decisions (Fred, 2026-12-29)

1. ✅ D73: the union rule, as for `false` (#2269): a map next to an allOf takes the keys that no member declares.
2. ✅ Two maps: `Square: {allOf: [{$ref: Shape}, {properties: {side}, additionalProperties: {type: string}}]}` with
   `Shape` holding a map too. The inline member is hoisted to `SquareAO1P1`, which `Square` embeds; its map takes
   `extra`, `Square.Shape` stays empty, and the payload round-trips. Keep as is.
3. ✅ D74: reject under strict, release note only. Authors who pass the flag want strict; the hierarchy was lenient by
   mistake.

## Achievements

1. ✅ Step 1, `4facf1299` (2026-12-29) ⭐⭐: `GenUndeclaredKeys{Declared, Reject, Field, Value}` replaces `StrictAllOf`,
   `DeclaredKeys` and `ExtraKeys`; the reject loop is the `undeclaredKeysRejected` template; `sub-type.gotmpl` reads
   `UndeclaredKeysMap` (a map owner only). Regen-diff empty in 4 modes, sweep unchanged (30 differences).
   Short of the plan: two builders remain, `markStrictMembers` (allOf) and `undeclaredKeysOf` (subtypes). They
   converge as steps 2–4 add the owners: the chain's map, `Reject` for subtypes, the map next to an allOf.
2. ✅ D64, `d8b969ce6` (2026-12-29) ⭐⭐: `GenSchema.ImplKeys` (own map, else `UndeclaredKeysMap`) drives the unexported
   struct's decoder; `parentDefinition` passes the chain's map (`AdditionalProperties`, `MapField`, value expression)
   and clears `IsSubType` on the flat intermediate, which also removed a known divergence of
   `TestPolymorphism_AgreesWithFlags`. Fixture `testdata/bugs/intermediate-map` (default, strict, deep copy) found a
   validator bug (`range m`) that the sweep missed: the sweep needs value validations (step 5).
3. ✅ D74, `e5afa8423` (2026-12-29) ⭐⭐: `rejectUndeclaredKeys` sets `Reject` on subtypes, `HasBaseType` holders,
   base and intermediate types (union of declared keys + discriminator); skips own map, capturing member, `x-go-type`.
   The `undeclaredKeysRejected` define moved to `schemapolymorphic.gotmpl` (the impl serializer could not reach
   `serializers/`). The regen caught fixture 3133: a discriminator that is not a property must count as declared.
   Sweep: 6/168 left, all D73. Strict regen: 53 specs gain reject blocks, builds unchanged.
4. ✅ D73, `4dd0263e8` (2026-12-29) ⭐⭐: `schema.gotmpl` checks `AllOf` before `IsAdditionalProperties`; `hasOwnMap`
   makes the composed type the keeper (`UndeclaredKeys` with the union, `Field`/`Value` filled after
   `buildAdditionalProperties`), capturing members get `OwnKeysOnly`, strict rejects nothing. `all-of.gotmpl` TODOs
   for the own map replaced (decode + encode). Sweep: 0/168. No corpus spec has an allOf with its own map (checked
   with a loads-based probe), so the regen is identical; fixture `testdata/bugs/allof-map` covers it.

## Appendix: template API

Custom templates read `GenSchema` fields: a released field stays, with its meaning.

- `HasAdditionalProperties` (released): the type holds a map of extra keys (`AdditionalProperties`, `MapField`). Read by
  the struct body, the validator, deep copy, the all-of serializer and the markdown docs. Unchanged: it is the layout
  of one type. `UndeclaredKeys` sits one level up: which map of a composition owns the keys nobody declares. With no
  composition, the owner is the type's own map.
- `IsAdditionalProperties` (released): a struct with properties and a map. Set by the flag swap in
  `buildAdditionalProperties`, which also clears `IsComplexObject`, so every "is a struct" test reads
  `IsComplexObject || IsAdditionalProperties` (5 in `model.go`, `deep_copy.go`, `enum.go`). Unchanged, except that it
  no longer picks the decoder alone: `serializers/schema.gotmpl` tests `AllOf` first (D73).
- The flag swap stays for v0.x. v2 invariant for `codegen-quirks.md`: one flag says "struct", another says "has a map".
- `StrictAllOf`, `DeclaredKeys`, `ExtraKeys`, `GenExtraKeys`, `CapturesKeys`: not in v0.38.0 (#3667 and later), so step
  1 may fold them into `UndeclaredKeys` without breaking a released template. `CapturesKeys`, `SiblingKeys`,
  `OwnKeysOnly` and `OwnKeys` stay on the members: they split the keys between members, not across the composition.

## Appendix: risks

- Step 1 touches the decoders of every composed type. Its only proof is an empty regen-diff, so the model must
  reproduce the `CapturesKeys`, `SiblingKeys` and `OwnKeysOnly` cases of #3667 byte for byte; these stay on the members.
- D64 adds a map field to intermediates and leaves below them: new exported fields, an API addition, no removal.
- D73 changes the Go value of `T`: `R` and `A` get their values, the map loses `r` and `a`. Code that read declared
  keys from the map breaks. That code relied on a defect.

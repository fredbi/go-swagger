# Discriminator issues vs the lab branch (2026-12-27)

Lab: `lab/polymorphic-roles` at 2fa87197b (rebased on master b73dde614). Master binary: 8790e6a2e.
Scratch: `/home/fred/tmp/claude-1000/s/894382111625/scratchpad/issues.fZTp` (`gen.sh <spec> <kind>`, specs `s*.yml`,
issue specs `issue*.yml`, round-trip tests `out/lab/*/models/rt_test.go`).

The open issues labelled `discriminator` are #232, #1570, #1757, #2198, #2220, #2413. A text search for
"discriminator"/"polymorphic" finds only #150 (SSE) and #876 (tuple validation) besides them: unrelated.

## Build (go build -gcflags=-e error count, master → lab)

| Spec | model | server | client |
|---|---|---|---|
| #2198 issue spec | 9 → 0 | 9 → 0 | 9 → 0 |
| #2413 issue spec | 8 → 0 | 8 → 0 | 8 → 0 |
| #2220 issue spec | 0 → 0 | 0 → 0 | 0 → 0 |
| s2198 (adds `owner.pets: $ref pets`) | 12 → 3 | | |
| s1570 (map definition + map property) | 0 → 0 | | |
| s2413 (adds `required: [type]` in the allOf member) | 8 → 2 | | |
| s2220wa (`additionalProperties` next to `allOf` on the subtype, D36) | gen fails → gen fails | | |
| sref (properties `$ref` to a named array and a named map) | 12 → 3 | | |

## Round trips (lab)

- #2198: `[]TestItem` decodes to `*TestImplOne`, `*TestImplTwo`; validates. Marshals `"TestType":"impl1"` (D42).
- #1570: `PetMap` and `Owner.byName` decode to `*Dog` and marshal back.
- #2413: `UnmarshalParentType` of a child payload gives `*ChildType` with all four fields.
- #2220: `{"type":"component","name":"n","extra":42}` loses `extra`.
- D33: `{"petType":"pet","name":"Tom"}` decodes to `*pet` with `name=""`, marshals `{}`.
- #1757: unknown value fails with `invalid petType value: "cat"` (unchanged, by design).

## Remaining gaps found

- G1 (#2198): a property `$ref` to a named array of a base type gets the getter suffix: `m.List()` on a slice field.
  Map `$ref` works.
- G2 (#2413): the discriminator declared `required` inside an allOf member of the root renders `Type() *string` and
  returns a constant: the member's schema has no `discriminator` key, so `buildProperties` does not force it
  non-nullable (`model.go` `sg.Schema.Discriminator == k`).
- D42 (master too): a discriminator renamed with `x-go-name` is marshalled under the Go name
  (`json:"TestType"` in the subtype `MarshalJSON`), decoded under the JSON name.
- 1487 fixtures on the lab: only A2 (`trivial_in_tuple.go`, `tuple_of_base_types.go`, 3 errors each) and D7
  (2 runs in 3 on fixture-polymorphism, `my_base_type.go` and subtypes, 5 errors each).

## Fixed on the lab (2026-12-27)

- G1: ed9844891 `fix(generator): build a $ref property to a named array of a base type`. Fixture
  `map-of-base-type.yaml` gains `Household` (`$ref` to `Pets` and `PetsByName`); sref builds and round-trips.
- G2: a130b314a `fix(generator): do not make a discriminator required in allOf a pointer`. New fixture
  `composed-root.yaml` (#2413 shape with `required: [type]` in the member), in `TestGenerateAndBuild`; s2413 builds
  and round-trips, also with `--with-flatten=full` (2 → 0 errors).
- Regen diff on the 11 harness specs: only `household.go` changes (G1); fixture-polymorphism varies with D7 alone.

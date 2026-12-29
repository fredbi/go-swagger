> [!NOTE]
> Last revision: 2026-12-22 — committed on release-v039 (f00ccbfa5, 4b93f15eb, d3448b7c5), strfmt v0.28.2 bump d5e6405df.

# DeepCopy methods on models (#2129)

## Summary

`--with-deep-copy` adds deep copy methods to the generated models. Fred's requirements (2026-12-22):

* opt-in flag `--with-deep-copy`, off by default: no change to generated code without it;
* the method names are reserved for properties (#1857, `typeMethods`), when the flag is on;
* a field whose type already has a `DeepCopy` (strfmt types, other models, external types) is copied with it;
* the flag is offered by the playground (`hack/codegen-playground/web/src/lib/flags.json`).

## Context

* `strfmt` has `DeepCopyInto(out *T)` and `DeepCopy() *T` on pointer receivers, for every format type (`Binary`, `Base64`,
  `DateTime`, `UUID`, …). This is the Kubernetes convention (`deepcopy-gen`), which the issue cites.
* Precedent for an opt-in model method: `--with-stringer` (#872). Option in `cmd/swagger/commands/generate/model.go`,
  `GenOpts.WantsStringer`, `schemaGenContext.WantsStringer`, condition at the end of `makeGenSchema` (struct, tuple, map
  shapes, not interfaces nor base types), template `serializers/stringer.gotmpl` called from `schema.gotmpl`.
* Model shapes: struct (with properties, with `allOf`, with `additionalProperties`), subtype, base type (interface),
  tuple, named slice or map, aliased primitive, enum.

## Trajectory

1. ✅ Decide the open questions below (Fred, 2026-12-22)
2. ✅ Option, `GenSchema.WantsDeepCopy`, reserved names
3. ✅ Template `serializers/deep-copy.gotmpl`, driven by `GenSchema.DeepCopyPlan` (generator/deep_copy.go)
4. ✅ Tests [🏁]: build fixture with every field kind; a Go test in the generated package that mutates the copy and checks
   the original is unchanged
5. ✅ Playground flag, usage docs, model options reference, v0.39 migration note [📚]

## Actions

### Design

1. 📝 **Methods**: `DeepCopyInto(out *T)` and `DeepCopy() *T`, pointer receiver, `nil` in gives `nil` out. Same shapes as
   `WantsStringer`: struct, tuple, named map. Added: named slice (`type Pets []*Pet`). Not on aliased primitives nor enums:
   assignment copies them.
2. 📝 **Copy of a field, decided at generation time** from the resolved type:

   | Field type | Copy |
   |---|---|
   | primitive, enum, `strfmt` value with no reference (`DateTime`, `UUID`, …) | assignment |
   | `strfmt.Binary`, `strfmt.Base64` (slices) | their `DeepCopyInto` |
   | generated model | its `DeepCopyInto` |
   | pointer to any of these | `nil` stays `nil`, else a new value, copied as above |
   | slice, map | new slice or map, each element copied as above |
   | embedded `allOf` member | its `DeepCopyInto` on the embedded field |
   | external type (`x-go-type`) | run-time check: `DeepCopy()` if the type has one, else assignment |
   | polymorphic field (base type) | generated `deepCopy<Base>`, a type switch over the known subtypes |
   | `any` (untyped schema) | `jsonutils.FromDynamicJSON` (JSON round trip); assignment if it fails |
   | stream (`io.ReadCloser`), file | assignment: a stream cannot be copied |

   For `strfmt` types, "use their `DeepCopy`" only matters for the slice types: the others are values, and assignment is
   their deep copy. The generator calls `DeepCopyInto` on every `strfmt` type anyway, so it needs no list.
3. 📝 **Reserved names**: `DeepCopy` and `DeepCopyInto` in `typeMethods` when `WantsDeepCopy`. Keep the comment in sync.

### Decisions (Fred, 2026-12-22)

1. ✅ **`DeepCopyInto` as well?** Yes. Proposal: yes. Nested models then copy into the field without an allocation, and the
   pair matches `strfmt` and Kubernetes.
2. ✅ **Polymorphic fields**: type switch, as `Unmarshal<Base>` already does. (a property of type `Pet`, an interface). Options:
   * a type switch over the known subtypes, in a function generated next to the base type: `deepCopyPet(in Pet) Pet`.
     The generator knows the subtypes (`Discriminates`). `Unmarshal<Base>` returns pointers (`*Dog`, or `*pet` for the
     private struct of the base type): the cases match those. An implementation it does not know is assigned. Proposal.
   * a method `DeepCopyPet() Pet` added to the interface, with the flag: cleaner calls, but it changes the interface.
   * a JSON round trip through `UnmarshalPet`: slow, and an error to drop.
3. ✅ **`any` fields**: `swag/jsonutils.FromDynamicJSON`.: their values come from JSON (`map[string]any`, `[]any`, scalars). Options:
   * a recursive copy of JSON values. It needs one helper per models package, so one more generated file;
   * assignment, documented as a shallow copy. Proposal for now: no new file, and a note in the docs.

### Implementation notes (2026-12-22)

* The Go type text of a value decides the copy (`DeepCopyPlan`): `*T`, `[]T`, `map[string]T`, a name. An element takes its
  type from its container's text: the element schema's own `GoType` and `IsNullable` do not match it
  (`map[string][]VMTypeJSON` holds `[]*VMTypeJSON` elements by their schema, cloudbreak spec).
* Flags that misled: `IsBaseType` on a property marks a base property kept in a private field (polymorphic is
  `HasDiscriminator`); a struct with additionalProperties can carry `IsMap`; a named map definition has its own name as
  `GoType` (the underlying type is `AliasedType`); embedded allOf members are nullable but embedded as values.
* Extra types (inline objects turned into types, `makeNewStruct`) now inherit `WantsDeepCopy`: the parent calls them.
  Fred (2026-12-22): inheriting only DeepCopy is fine for now; stringer and getters stay as they are.
  They do not inherit `WantsStringer` nor `WantsGetters` (pre-existing, left alone).
* The template repository reaches a `define` only through its file's template: `serializersDeepCopy` is the entry point.
* ✅ `strfmt.Base64.DeepCopyInto` shared the bytes in strfmt v0.28.1. Fixed in v0.28.2: go.mod bumped, the `bytes` kind
  removed, Base64 uses its DeepCopyInto. The behavioral test fails on v0.28.1 and passes on v0.28.2.
* Pre-existing, not fixed: a named array of a base type (`pets: [pet]`) does not build, with or without the flag.

### Checks (2026-12-22)

* `fixture-2129.yaml` (server harness): builds, then a test in the generated models package changes every reference of a
  copy and checks the original. Sabotage: a shallow `Item.DeepCopyInto`, and slices copied shallowly, both fail it.
* 97 specs of `hack/codegen-testdata.yaml`, models with and without the flag (12 with `--skip-validation`): 94 build in
  both; 3 fail in both, with no new error from the flag except cascades of `invalid recursive type` (#1767).
* The fixture is not in `hack/codegen-testdata.yaml`: its x-go-type import path is rewritten by the test.
* Playground: `TestFlagCatalogComplete` needs a go.work with the root and the playground; it also caught
  `--stop-on-name-conflict`, missing since `671a725f0`.

### Out of scope

* `generate cli`, contributed templates
* Parameters and responses: the issue asks for models

## Achievements

1. ✅ #2129 implemented (2026-12-22), committed d3448b7c5 (playground: f00ccbfa5, 4b93f15eb)

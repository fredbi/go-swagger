> [!NOTE]
> Last revision: 2026-12-28 — Fred approved; lab `lab/base-name-payload` (worktree `.worktrees/base-name-payload`, from
> 36f9180af). #3639 committed as e3807491d; D63 (deep copy of an intermediate type) is the second commit
> on the same branch, per Fred. Found D63, D64, D65 (ledger).

# A payload whose discriminator names the base type (#3639)

## Summary

`Unmarshal<Base>` decodes a payload whose discriminator names the base type (`{"kind":"Animal"}`) or an intermediate
type (`{"kind":"Mammal"}`) into the unexported struct behind the interface (`animal`, `mammal`). That struct has
unexported fields and no JSON methods: `json` fills nothing, every field is lost, and the value marshals as `{}`. No
error is returned. Fix: give the unexported struct an `UnmarshalJSON` and a `MarshalJSON`, as subtypes have.

## Context

- Ledger: D33 of the polymorphism review, N1 in `references/polymorphic-roles/new-issues.md`, issue #3639 (v0.x).
- #3644 (Go shape of a base type, v2) lists the same round trip as requirement 2. Fixing it in v0.x does not change the
  Go shape: the struct stays unexported, the methods are new.
- Render path: `schemapolymorphic.gotmpl` declares `type {{ camelize .Name }} {{ template "schemaBody" . }}` and its
  accessors. `serializers/polymorphic.gotmpl` decodes with `var result {{ .GoType }}; consumer.Consume(buf2, &result)`
  (`PolyCases` without `Factory`, and the `Discriminates` fallback).
- `serializers/sub-type.gotmpl` already does the work for subtypes: a `base` struct with exported fields for the
  inherited properties, `polymorphicDecoder` for properties holding polymorphic values, then assignment to the private
  `<name>Field` fields; `MarshalJSON` concatenates the exported view. The unexported struct needs the same, with all
  its properties inherited.
- Accessors: the discriminator getter returns the constant `DiscriminatorValue` (`"Animal"`, `"Mammal"`), so
  `MarshalJSON` writes the discriminator back.

## Trajectory

1. ✅ Probe matrix on master (default, objmap, strict), fixture written by hand, no `--with-expand`:
   - value: root (`Animal`), intermediate (`Mammal`), leaf (`Dog`, control);
   - position: top-level `Unmarshal<Base>`, a property, an array, a map, a tuple element, `additionalProperties`;
   - base type content: plain fields, a renamed field (`x-go-name`), a required field, a validated field, a property
     holding a polymorphic value (`friend: $ref Animal`), an array and a map of them, a nullable field;
   - base type declared with plain `properties` (M6: an `allOf` base type stays v2).
2. ✅ Template: `UnmarshalJSON` and `MarshalJSON` on the unexported struct, in `schemapolymorphic.gotmpl`, sharing
   the `base` decoding of `sub-type.gotmpl` where it can (extract a sub-template instead of copying it).
3. ✅ Check the discriminator: `UnmarshalJSON` on `animal` rejects a payload naming another type (422), as subtypes
   do.
4. ✅ Fixture `testdata/bugs/3639` with a round-trip and validation program; unit test on the rendered methods.
5. ✅ Build check over the testdata specs (default, objmap, strict): it caught two regressions, both fixed and covered:
   a discriminator of a named type (`PetType`, `strfmt.Hostname`; 4 specs) and a base type without properties under
   `--with-object-as-map` (`testdata/bugs/3133`). Committed e3807491d.
6. ✅ D63 in a second commit (f1285a6fe): `deepCopy<Base>` dispatches an intermediate to `deepCopy<Intermediate>`; the intermediate's
   own properties use the private fields.

## Open questions

- ✅ Base type with `additionalProperties`: handled for the root's unexported struct (field `<Type>`, already declared
  by `schemaBody`, filled by nothing). An intermediate drops them like its leaves do on master: D64, out of scope.
- ✅ `Validate` on the unexported struct validates the decoded fields (`name` minLength, `legs` maximum, required).
- The template extracts nothing from `sub-type.gotmpl`: the subtype serializer is built around `.AllOf` members, the
  unexported struct has all its properties in `ChainProperties`. A 60-line sub-template `polymorphicImplSerializer`
  reuses `polymorphicDecoder` and `jsonFieldTag`.

## Actions

1. ✅ Fred approves the plan.
2. ✅ Probe, then implement. ⏳ Commit after Fred's yes.

## Achievements

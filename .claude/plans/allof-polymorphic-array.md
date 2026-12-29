> [!NOTE]
> Last revision: 2026-12-28 — lab `lab/allof-polymorphic-array` (worktree `.worktrees/allof-polymorphic-array`, from master
> 97bd94951). Fred picked option B (2026-12-28). D58 and D59 moved to the ledger
> [go-swagger-defects.md](go-swagger-defects.md), no GitHub issues. Lands third in the merge stream, after the
> deep-copy batch.

# A polymorphic property inside an inline allOf (#3679)

## Summary

A property declared as an inline `allOf` renders as an anonymous Go struct. When one of its inline members holds a
polymorphic value (a `$ref` to a base type, or an array or a map of them), the generated code does not build or loses
data: an anonymous struct cannot declare the accessors and JSON methods a polymorphic property needs. The probe also
found two older defects of anonymous `allOf` structs, unrelated to polymorphism, that any fix runs into.

## Context

Probe spec and harness: `scratchpad/ap/spec.yaml`, `scratchpad/ap/roundtrip_test.go`, `scratchpad/ap/run.sh`.

Master (97bd94951), property `allOf` with one inline member holding:

| Member holds | Result |
|---|---|
| `$ref Pet` (`inlineOne`) | does not build: private `oneField`, no accessor |
| `[]Pet` (`inlineMany`), #3679 | does not build: private `manyField`, no accessor |
| `map[string]Pet` (`inlineMap`) | builds; decode fails: `cannot unmarshal object into ... of type models.Pet` |
| `[][]Pet` (`inlineGrid`) | builds; decode fails, same error |

These already work: a named member (`allOf: [$ref StockNamed]`), an inline `allOf` in array items or map values (hoisted
to `ShopInlineInItemsItems0`, `ShopInlineInMapAnon`), and inline members of a top-level definition (`TopInline`,
`TopMixed`): a named type gets the accessors and its own `UnmarshalJSON`.

Older defects of anonymous `allOf` structs, on master, no polymorphism needed:

- ❌ **D58 — promoted `UnmarshalJSON` loses data.** `allOf: [$ref Plain, $ref StockNamed, {note}]` in a property:
  `StockNamed` has its own `UnmarshalJSON`; embedded in the anonymous struct, the method is promoted and decodes the
  whole struct. `label` and `note` are lost, silently.
- ❌ **D59 — `$ref` members are not validated.** `allOf: [$ref Named]` in a property: `Shop.validateRefOnly` returns nil,
  `Named.Validate` is never called. Inline members are validated (their properties are fields of the struct).

## Trajectory

1. ✅ Reproduce and probe the matrix: member content (one, array, map, grid) × position of the `allOf` (property, items,
   map value, definition) × member inline or `$ref`.
2. ✅ Choose the fix: B (Fred, 2026-12-28).
3. ✅ Fixture `testdata/bugs/3679` with a round-trip and validation program; unit test on the hoisting decision.
4. ✅ Regen-diff, 490 specs × default, objmap, strict (B): no generated output changes, same 111 failing runs.
5. ✅ D58 and D59 recorded in [go-swagger-defects.md](go-swagger-defects.md), out of scope here.

## Options

**A. Hoist the member** (tried, `ap1`). An inline member holding a polymorphic property, in an anonymous composed type,
becomes `<Name>AllOf<i>` and is embedded. The 9 round-trip cases pass. But the hoisted member is now a `$ref` member, so
it falls into D58 (with a sibling member, `inlineMixed` loses `label` and `note`) and D59 (no validation:
`inlineMany.many.0.bark` is not checked).

**B. Hoist the property** (recommended, prototyped: `composesPolymorphicProperty` in the `buildProperties` hoisting
condition; 11 round-trip and validation cases pass, the #3679 spec builds, `stock` is `*ShopStock`). When the anonymous `allOf` struct cannot carry its members, hoist the whole
property as a named type (`ShopInlineMany`), as `buildProperties` already does for a plain inline object. A named
composed type gets the allOf serializers and validators (`TopMixed` round-trips and validates). Trigger: an inline
member holds a polymorphic value. The cases it changes do not build or lose data today, so no working Go type changes.

**C. B, plus D58 and D59** (⛔ not picked). Widen the trigger to every anonymous `allOf` property where the struct cannot do its job: a
`$ref` member with its own `UnmarshalJSON` next to another member (D58), or a `$ref` member with validations (D59). This
changes the Go type of properties that build today (`struct{ Named }` becomes `ShopRefOnly`). Fixing D59 alone in the
validator template (call `Validate` on each embedded member) keeps the types.

## Actions

1. ✅ Fixture `testdata/bugs/3679` (fails to build on master in default, objmap and strict modes, passes with the fix),
   unit test `TestGenerateModel_PolymorphicInInlineAllOf`, full suite, lint: green. Lab rebased on master 9b90f6007.
2. 📝 Rebase on master after the deep-copy batch merges; rerun the regen-diff.
3. 📝 Commit and PR, after Fred's yes.

## Achievements

- ✅ Probe and matrix (2026-12-28).

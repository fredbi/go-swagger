> [!NOTE]
> Last revision: 2026-12-28 — PR #3699 open (branch `fix/json-facing-names`, commit on master e2118d172). Fixture covers
> named and anonymous cases; holder inline objects (`SlotName`, `EntryRank`) leaked on master too.

# JSON-facing names

## Summary

`GenSchema.Name` holds the Go name when a property has `x-go-name`; the JSON name is in `OriginalName`. Templates that
need the JSON name (struct tags, keys, discriminator comparisons, error paths) read either field, so a renamed property
is right in some code paths and wrong in others. #3643 is the visible case (a renamed discriminator is marshalled under
its Go name).

Fred (2026-12-27): fix in v0.x, in a lab branch of its own.

## Context

- `makeGenSchema` sets `GenSchema.Name = sg.GoName()`; `goName` returns `x-go-name` when set. `OriginalName = sg.Name`.
- `PrintTags` (`structfield`) uses `OriginalName`: plain struct fields are right.
- On `GenParameter` and `GenHeader`, `.Name` is the wire name: those templates are right.

## Trajectory

1. ✅ Audit by probe: every `x-go-name` prefixed `Zq`, then grep the generated server and client for `Zq` inside
   string literals and struct tags, plus a round-trip program. Plain types, allOf composition, nested inline objects,
   map values, parameters, response headers and validation paths were all right. Only the polymorphic templates leaked.
2. ✅ Fix the JSON-facing uses (`OriginalName`), keep `Name` semantics as they are (changing `Name` itself is v2).
3. ✅ Fixture `testdata/bugs/3643` with a round-trip program; regen-diff against master.
4. 📝 Commit, then PR (ask first).

## Actions

1. 📝 Commit `fix(generator): use the JSON name of renamed properties of polymorphic types` (Fixes #3643).

## Achievements

### Fix (2026-12-28) ⭐⭐

- 17 template comparisons `DiscriminatorField` vs `.Name` → `.OriginalName` (`schemabody`, `schema`,
  `schemapolymorphic`, `sub-type`, `deep-copy`, `schemavalidator`); 7 `jsonFieldTag .Name` in the base/subtype struct
  bodies; 3 Go comparisons (`enum.go` ×2, `model.go`); the subtype's "invalid <discriminator> value" message.
- A renamed discriminator was a regular property: stored in a private field, its getter returned that field instead of
  the constant, a wrong value was accepted, and keys were written under Go names (`{"PetKind":"Dog","PetName":"Rex"}`).
  An intermediate type's own renamed property leaked too (`MammalFur`).
- Fixture fails on master in 5 of 6 subtests, passes in the lab.
- Regen-diff (490 specs, default/objmap/strict, no expand): no output change; the only diff is the known
  non-determinism of `1487/fixture-polymorphism` (3 or 18 errors at random on both sides; fixed in PR #3684).

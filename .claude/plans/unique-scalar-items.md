> [!NOTE]
> Last revision: 2026-12-22 — committed on release-v039 (23b3b1cce).

# unique-scalar-items

## Summary

Generated validators call `validate.UniqueScalarItems` / `validate.UniqueScalarPointerItems` (validate v1.1.0) for arrays
of scalars, and keep `validate.UniqueItems` for everything else.

## Context

A `go/types` probe on a server generated from `testdata/enhancements/unique-items/fixture-unique-items.yaml` printed the
static type at each `validate.UniqueItems` call. Findings that shaped the design:

- `x-go-type` items look primitive (`IsPrimitive=true`): the external type block must clear `IsScalar`;
- nested query arrays check the raw split `[]string` (`xIIC`), body arrays (`SkipParse`) check typed slices;
- `buildArray` decides `[]*` with its own rule (`elProp.GenSchema.IsNullable`), not the one of `resolveArray`.

## Trajectory

1. ✅ `resolvedType.IsScalar`, set where the resolver sets `GoType` (`isScalarGoType` in `formats.go`, with
   `nonScalarFormatters` for the strfmt exceptions); `$ref` inherits it; external types clear it
2. ✅ `simpleResolvedType` fills `ElemType` for arrays; `buildArray` syncs `ElemType.IsNullable` with the `[]*` it writes
3. ✅ templates switch on `.ElemType.IsScalar` / `.ElemType.IsNullable` (`schemavalidator.gotmpl`,
   `server/parameter.gotmpl`, plus the raw split-string case)
4. 🏁 ✅ `TestIsScalarGoType` checks the exception list against `strfmt.Default.GetType` kinds; fixture `unique_items`
   builds (sabotage `isScalarGoType → true` fails the build)
5. 📚 ✅ migrate v0.39 page: needs validate ≥ v1.1.0
6. ✅ committed 23b3b1cce

## Achievements

- ✅ 31 of 43 probe calls use the scalar helpers; the 12 left are all non-scalar ⭐⭐
- ✅ body `[]models.Color` is now caught too: `$ref` carries `IsScalar` across packages
- ⛔ first version (`unique_items.go`, a side structure deciding from type text): dropped on review

## Appendix: side finding

- ✅ fixed in 2bd04a56a: locals of the URL builder (P, J) and of WriteResponse (H) take a suffix; server and client
  setters suffix their argument with Arg when it equals the receiver. Fixture `local_names` (server + client) builds.

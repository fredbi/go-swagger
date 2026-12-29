> [!NOTE]
> Last revision: 2026-12-22 — committed on release-v039 (ed1b32ed4). PR #2807 to close once released, with Fred's go-ahead.

# Vendor extensions in templates (#839)

## Summary

Give custom templates every `x-*` extension of the spec, on the object that carries it, and add template functions to
test for an extension and fetch its value. PR #2807 copies all schema extensions in `resolvedType.setExtensions`; that
covers primitive types only and leaves the other gaps below. Target: v0.39.0, branch `release-v039`.

## Context

* Templates read `.Extensions` today; the doc page `customization/templates/templates.md` shows
  `index .Extensions "x-max-bytes"` on a primitive field. Nothing documents where `.Extensions` is filled.
* Fields that exist: `GenOperation`, `GenParameter`, `GenResponse`, `GenSecurityScheme` (`map[string]any`), and
  `resolvedType.Extensions` (`spec.Extensions`), promoted into `GenSchema`, `GenHeader`, `GenItems`.
  `GenApp` has `Info` and `Tags` (raw `spec` types, with their extensions), but not the root extensions of the spec.
* Probe on a spec with one extension per object kind (2026-12-22), `GenSchema.Extensions`:

  | Filled | Empty |
  |---|---|
  | primitive, enum, format (`strfmt`) properties | object definitions (`obj`, `other`) |
  | array and map properties, AP of a map | inline object property, and the extra type made from it |
  | `$ref` property (its own sibling extensions) | object items of an array, and their extra type |
  | named array and its items | `allOf` definition and its members |
  | tuple elements | tuple definition |

* Not checked yet: `GenHeader`, `GenItems` of a parameter, path-item extensions (`x-path` on `/pets`), tag extensions
  on `GenOperationGroup`.
* `spec.VendorExtensible.UnmarshalJSON` keeps the key as written (`x-Foo`), but `Extensions.GetString` and friends
  lower-case the key: they never find `x-Foo`. A template must not rely on those methods.
* `setExtensions` writes `x-go-custom-tag` into `rt.Extensions`. Copying the spec map as PR #2807 does would alias it:
  clone it.

## Trajectory

1. ✅ Fill `Extensions` on every template data object that matches a spec object with extensions
   * `GenSchema` of every kind: object, inline object, extra types, items, `allOf` and its members, tuple.
   * `GenHeader`, `GenItems`, `GenOperationGroup` (from its tag), `GenOperation` path-item extensions, `GenApp` root.
2. ✅ Template functions to test and fetch an extension, with the key as written.
3. ✅ 🏁 Tests: a table test over the probe spec (every object kind filled), and a fixture with a custom template that
   uses the functions and builds.
4. ✅ 📚 Docs: one section in the templates page (where `.Extensions` lives, the two functions), migrate v0.39 note.

## Actions

1. ✅ Settle the open questions with Fred.
2. ✅ Extend the probe to the operation side, then fill the gaps of step 1.
3. ✅ Add the functions to `generator/internal/funcmaps`.
4. ✅ Tests and docs.
5. ✅ Committed ed1b32ed4.

## Decisions (Fred, 2026-12-22)

1. Trajectory steps 1–4 approved.
2. `hasExtension .Extensions "x-foo"` and `extension .Extensions "x-foo"`, taking the map.
3. `$ref`: moot. JSON schema draft 4 ignores `$ref` siblings, and a `$ref` becomes a Go type: extensions do not bubble
   up across a `$ref`. No merge. The sibling extensions a `$ref` property already carries stay (go-swagger reads
   `x-order`, `x-go-custom-tag`, `x-omitempty` there).
4. Path-item extensions: a separate `PathExtensions` field on `GenOperation`.
5. Key case: not a defect, a historical design choice in go-openapi/spec. Leave spec alone. The functions use direct
   map access, so the key matches as written.

## Achievements

1. ✅ Data model (2026-12-22) ⭐⭐
   * `GenSchema`, `GenHeader`, `GenItems` get their own `Extensions spec.Extensions` field, which shadows the promoted
     `resolvedType.Extensions` (the pattern `GenParameter` already used). `makeGenSchema` fills it once from
     `sg.Schema.Extensions`, so every schema kind gets it, including extra types made from inline objects.
   * New: `GenOperation.PathExtensions`, `GenOperationGroup.Extensions` (from the spec tag `analyzeTags` picked, none on
     `x-go-operation-tag`), `GenApp.Extensions` (root).
   * Every copy is a `maps.Clone`: a template using sprig `set` cannot change the spec.
   * Inline body schemas become an extra type (`PostPetsBody`): the extensions sit there, the body param holds a `$ref`.
2. ✅ `hasExtension` and `extension` in `goswaggerFuncMap`: direct map access, key as written.
3. ✅ 🏁 `TestVendorExtensions` (table over `fixture-839.yaml`), `TestExtensionFuncs`, fixture `vendor_extensions_839`
   with a custom `model/annotations.gotmpl`. Sabotage (drop the `makeGenSchema` line) fails both.
4. ✅ 📚 templates.md "Vendor extensions" section, function table row, migrate v0.39 note.

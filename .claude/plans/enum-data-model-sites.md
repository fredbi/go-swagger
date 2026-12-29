> [!NOTE]
> Last revision: 2026-12-24 — survey of master 816b55dcd, for step 1 of [enum-data-model.md](enum-data-model.md)

# Enum sites in the templates

Every enum in a model renders up to four symbols. Templates build each name inline, from the type being rendered (`$`)
and the schema carrying the enum (`.`). `V` is `pascalize (cleanupEnumVariant value)`; constants exist only for strings.

## Declarations (`schemavalidator.gotmpl`, `define "schemavalidator"`)

| Site | Constants | Slice var | Validate method | Values func |
|---|---|---|---|---|
| definition (`.Enum`) | `{GoType}{V}`, type `GoType`; if not a formatter, or a formatter with a string zero | `{camelize Name}Enum` | `validate{GoName}Enum` | `{GoName}EnumValues` |
| definition items (`.ItemsEnum`) | `{GoName}Items{V}`, type `ItemsEnumSchema.GoType` | `{camelize Name}ItemsEnum` | `validate{GoName}ItemsEnum` | `{GoName}ItemsEnumValues` |
| definition additionalProperties | none | `{camelize ap.Name}ValueEnum` | `validate{ap.GoName}ValueEnum` | `{$.GoName}ValueEnumValues` |
| property (`range .Properties`) | `{$.GoName}{pascalize p.Name}{V}`, type `p.GoType` | `{camelize $.Name}Type{p.GoName}PropEnum` | `validate{p.GoName}Enum` | `{$.GoName}{p.GoName}EnumValues` |
| property items | `{$.GoName}{p.GoName}Items{V}` | `{camelize $.Name}{p.GoName}ItemsEnum` | `validate{p.GoName}ItemsEnum` | `{$.GoName}{p.GoName}ItemsEnumValues` |
| property additionalItems | none | `{camelize $.Name}Type{p.GoName}PropEnum` ❌ same as property | `validate{p.GoName}Enum` ❌ same | `{$.GoName}{p.GoName}AdditionalItemsEnumValues` |
| property additionalProperties | none | `{camelize $.Name}{ap.GoName}ValueEnum` | `validate{ap.GoName}ValueEnum` | `{$.GoName}{ap.GoName}ValueEnumValues` |
| allOf member properties | as property | as property | as property | as property |
| tuple additionalItems (`.HasAdditionalItems`) | none | `{camelize Name}ItemsEnum` | `validate{GoName}ItemsEnum` | `{GoName}AdditionalItemsEnumValues` |

Notes:

- Property constants use `pascalize p.Name` (spec name), the items constants use `p.GoName`: an `x-go-name` on a
  property changes the items constants and not the property constants.
- ❌ A property with both an enum and an `additionalItems` enum declares the same var and method twice. Check whether
  that shape can occur (tuple property with an enum): if yes, it does not compile today.
- `null` values get no constant (`if ne . nil`); items constants have no such guard.
- `schema.gotmpl` adds, for a primitive definition with an enum: `New{GoName}`, `Pointer()`, `Default()` (#3593).

## Call sites

- `primitivefieldvalidator`, `slicevalidator`, `mapvalidator`, `objectvalidator`: `validate{GoName}{Suffix}Enum`,
  `validate{GoName}ValueEnum`, `validate{GoName}Enum` with the value expression. The suffix (`Items`, `Value`...) must
  match the declaration side.
- `validation/primitive.gotmpl` (parameters, headers, inline items): `validate.EnumCase(..., printGoLiteral .Enum, ci)`,
  no symbol.
- `server/parameter.gotmpl`: same, with a comment line listing the values.
- `cli/registerflag.gotmpl`: values in help text and shell completion.
- `validation/structfield.gotmpl`: `// Enum: [...]` doc line on the field.

> [!NOTE]
> Survey of 2026-12-23 on release-v039 (after `c521fc3d6`). Line numbers drift: grep the function names.

# Names lock file: where the generator derives Go names

Paths under `generator/`. "x-go-name" tells whether the site already reads the extension, and from which object.

| # | Site | What is named | x-go-name | Key |
|---|---|---|---|---|
| 1 | `model.go` `GoName()`, `makeGenSchema` (`goident.SchemaName`) | model type name, and the model file name | yes, definition (`GoName()` skips the identifier check) | `/definitions/{key}` |
| 2 | `types.go` `knownDefGoType`, `goTypeName` (from `resolveSchemaRef`) | Go type of every `$ref` to a definition | yes, target definition | `/definitions/{key}` |
| 3 | `discriminators.go` `discriminatorInfo` | base and subtype Go types | yes, definition | `/definitions/{key}` |
| 4 | `reserved_names.go` `resolvePropertyNames`, `model.go` `NewStructBranch` | property field name, then deconflicted | yes, property; never renamed | `.../properties/{p}` |
| 5 | `reserved_names.go` `ancestorProperties` | reserved field names of parent types | yes | as #4 |
| 6 | `model.go` `buildProperties` → `makeNewStruct` | hoisted anonymous object property (`PetTags`) | no | `.../properties/{p}` |
| 7 | `model.go` `buildArray` | `...Items0` | no | `.../items` |
| 8 | `model.go` `buildItems` | tuple element type `...Items{i}` | no | `.../items/{i}` |
| 9 | `model.go` tuple fields | `P0`, `P1`... | no | `.../items/{i}` |
| 10 | `model.go` tuple type | `{Name}Tuple{Index}` | no | not tracked |
| 11 | `model.go` `buildAdditionalItems` | `...Items` | no | `.../additionalItems` |
| 12 | `model.go` `buildAdditionalProperties` | `...Anon` | no | `.../additionalProperties` |
| 13 | `model.go` `buildAdditionalProperties` | `{Name}AdditionalProperties` field | no | `.../additionalProperties` |
| 14 | `model.go` `buildAllOf` | `...AllOf{i}` | yes, allOf member | `.../allOf/{i}` |
| 15 | `model.go` `makeNewStruct` | common step for #6 to #12 (`GoName(name)`, `ModelName` prefix when nested) | — | — |
| 16 | `shared.go` `gatherOperations`, `opKey` | operation name: operationId, or method + path | **no** | `/paths/{p}/{m}` |
| 17 | server, client, cli and filepaths templates | `GetPetParams`, handlers, constructors, file names | follow #16 | — |
| 18 | `operation.go` `handleResponse` (and default) | `GetPetOK` = `CamelName(op + status text)`, `op + " default"` | partly: replaces the status part only | `.../responses/{code}` |
| 19 | `operation.go` `MakeResponse` → `buildOperationSchema` | `GetPetOKBody` and nested hoisted types | no | `.../responses/{code}/schema` |
| 20 | `operation.go` `MakeBodyParameter` | `GetPetBody` (container `...ParamsBody`) | no | `.../parameters/body/{name}/schema` |
| 21 | `operation.go` `paramMappings`, `reserved_names.go` `resolveParameterNames` | parameter field, shared by client and server, deconflicted | yes, parameter | `in` + `name`: the index is lost in `ParamsFor` |
| 22 | `reserved_names.go` `resolveHeaderNames`, `operation.go` `MakeHeader` | response header field | yes, header | `.../responses/{code}/headers/{h}` |
| 23 | `operation.go` `analyzeTags` | tag package and import alias | yes, tag (also `x-go-operation-tag`) | `/tags/{i}` |
| 24 | `support.go` | operation group = package name | follows #23 | — |
| 25 | `shared.go` `titleOrDefault`, `appNameOrDefault` | API and app name | no (`--name`) | `/info/title` |
| 26 | `cli.go`, `cliFuncMap` | CLI command, group, flag variables | follow #16, #23 | — |
| 27 | `validation_constants.go`, `operation.go` `validationConstPrefix` | validation constants | derived | — |

Enum constants (round 2): built in templates, `schemavalidator.gotmpl` (several sites) and `schema.gotmpl` (enum
factory), with `funcmaps` `cleanupEnumVariant`. No `x-enum-varnames` support.

Notes:

- Pinning an operation name fixes every name derived from it, but `GetPetOK` and `GetPetBody` add a mangled suffix:
  lock them too.
- Pinning `/definitions/Pet` does not fix `PetItems0`: `makeRefName()` uses the definition key.
- Operation-level hoisted types are deduplicated per package by name (`support.go`).
- Under full flatten, analysis names hoisted definitions (`getPetOKBody`): mangler-independent, analysis-dependent.

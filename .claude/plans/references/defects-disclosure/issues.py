# Builds issues.md from the reduced specs. Run: python3 issues.py (from this directory)
import os
H=os.path.dirname(os.path.abspath(__file__))
def spec(f): return open(os.path.join(H,'specs',f)).read().rstrip()

I=[
dict(id='D30', labels='bug,generator,error messages', title='Generation panics on a schema with items but type object',
problem="""With `--skip-validation`, a definition that declares `items` but `type: object` makes the generator panic with
a nil pointer dereference in `NewSliceBranch`. The spec is invalid, and validation rejects it, but the generator
should return an error, not crash.""",
spec='d30.yml', cmd='swagger generate model --skip-validation -f d30.yml',
out="""panic: runtime error: invalid memory address or nil pointer dereference
github.com/go-swagger/go-swagger/generator.(*schemaGenContext).NewSliceBranch(...)
	generator/model.go:678
github.com/go-swagger/go-swagger/generator.(*schemaGenContext).buildArray(...)
github.com/go-swagger/go-swagger/generator.(*schemaGenContext).buildItems(...)""",
expected="Generation stops with an error that names the definition (`Tags`) and says that `items` requires `type: array`.",
workaround="Fix the spec: drop `items`, or set `type: array`."),

dict(id='D31b', labels='bug,model', title='Two inline item types with the same hoisted name: one property gets the wrong type',
problem="""Two inline array item schemas can get the same generated name. Here `Cluster.blueprintInputs[]` and
`Cluster.blueprint.inputs[]` both become `ClusterBlueprintInputsItems0`. Only one type is declared, and both
properties use it: `blueprintInputs` silently gets the item type of `blueprint.inputs`, and its own property
`propertyValue` is lost. The code builds, so nothing warns about it.""",
spec='d31-collide.yaml', cmd='swagger generate model -f d31-collide.yaml',
out="""// models/cluster.go
BlueprintInputs []*ClusterBlueprintInputsItems0 `json:"blueprintInputs"`
...
Inputs []*ClusterBlueprintInputsItems0 `json:"inputs"`
...
type ClusterBlueprintInputsItems0 struct {
	ReferenceConfiguration string `json:"referenceConfiguration,omitempty"`
}""",
note="There is no `propertyValue` field anywhere. Larger specs hit this too, e.g. `testdata/bugs/1277/fixture-cloudbreak-1277.json`, where the property order decides which item type wins.",
expected="Each inline item schema gets its own type, with its own properties; a name already taken gets a distinct name.",
workaround="Declare the item schemas as definitions and refer to them with `$ref`."),

dict(id='D32', labels='bug,model,enum,allOf', title='Enum of a property inside an inline allOf calls an undeclared validator',
problem="""When a property is an inline `allOf` whose member declares a property with an `enum`, the generated
`Validate` calls `validate<Name>Enum` for that nested property, but never declares it. The model does not build.
This happens with the default flatten and with `--with-expand`. In larger specs (`testdata/bugs/1479/fixture-1479-part.yaml`
with `--with-expand`), a nested property can also be checked against the enum of another property with the same
name.""",
spec='d32.yml', cmd='swagger generate model -f d32.yml && go build ./...',
out='models/config.go:65:14: m.validateIsolationEnum undefined (type *Config has no field or method validateIsolationEnum)',
expected="The enum validator of a nested property is declared, named after its full path, and checks that property's enum.",
workaround="Declare the inline member as a definition and refer to it with `$ref`, or use `--with-flatten=full`."),

dict(id='D33s', labels='bug,model,x-go-type,strfmt', title='x-go-type with a type of github.com/go-openapi/strfmt does not generate',
problem="""A property with `x-go-type` that names a type of `github.com/go-openapi/strfmt` stops the generation with an
import alias error. The same spec works with a type of any other package.""",
spec='d33s.yml', cmd='swagger generate model -f d33s.yml',
out='error in model Event while planning definitions: dev error: package aliased as "strfmtext" points to different packages: "github.com/go-openapi/strfmt" and "strfmt"',
expected="The property is typed `strfmt.DateTime`, and the model builds.",
workaround="Use `format: date-time` instead of `x-go-type` for the strfmt types."),

dict(id='D9', labels='bug,model,x-go-type,external types', title='A required $ref to an x-go-type with hints.kind interface calls Validate',
problem="""When a required property refers to a definition with `x-go-type` and `hints.kind: interface`, the owner's
`Validate` calls `Validate` on it. The external type has no such method, so the model does not build.""",
spec='d9.yml', cmd='swagger generate model -f d9.yml && go build ./...',
out='models/holder.go:41:18: m.Ext.Validate undefined (type io.Reader has no field or method Validate)',
expected="The generator checks that the required value is set, and calls `Validate` only on types that have it.",
workaround="Add `noValidation: true` to the `x-go-type` hints (documented in the external types guide); the model then builds."),

dict(id='D19', labels='bug,generator,mangling', title='An operation without operationId is silently replaced by another one',
problem="""An operation without `operationId` gets a name from its method and path (`GET /items` → `GetItems`). When
another operation declares that same name as its `operationId`, one of them replaces the other: the generated server
has a single `GetItems` operation, and the other route is gone. Nothing warns about it.""",
spec='d19.yml', cmd='swagger generate server -f d19.yml',
out="""restapi/operations/ holds only get_items*.go, and app_api.go registers one route:
o.handlers["GET"]["/items"] = NewGetItems(o.context, o.GetItemsHandler)
GET /a is not served.""",
expected="Both operations are generated with distinct names, or generation stops with an error that names the clash.",
workaround="Give every operation an explicit, unique `operationId`."),

dict(id='D22', labels='bug,generator,auth,mangling', title='Two security schemes with the same Go name do not build',
problem="""Security schemes whose names differ only by punctuation (`my-key` and `my_key`) both become `MyKeyAuth` in the
generated server, which then does not build.""",
spec='d22.yml', cmd='swagger generate server -f d22.yml && go build ./...',
out="""restapi/operations/app_api.go:57:3: duplicate field name MyKeyAuth in struct literal
restapi/operations/app_api.go:111:2: MyKeyAuth redeclared
(5 errors)""",
expected="Distinct schemes get distinct Go names, or generation stops with an error that names the clash.",
workaround="Rename one of the schemes."),

dict(id='D38', labels='bug,model,allOf,tags,go-yaml', title='--struct-tags yaml: allOf members are nested instead of inlined in YAML',
problem="""With `--struct-tags yaml`, a type composed with `allOf` embeds its `$ref` member as a Go struct without a
`yaml:",inline"` tag. YAML libraries then write the member's properties under a nested key, while JSON inlines them.""",
spec='d38.yml', cmd='swagger generate model --struct-tags yaml -f d38.yml',
out="""type Item struct {
	Named

	// size
	Size int64 `json:"size,omitempty" yaml:"size,omitempty"`
}

yaml.Marshal(Item{Named: Named{Name: "box"}, Size: 2}) gives:
named:
    name: box
size: 2""",
expected="""The embedded member carries `yaml:",inline"`, and the YAML output is `name: box` and `size: 2` at the same level,
like the JSON output.""",
workaround=None),

dict(id='D41', labels='bug,model,discriminator,allOf', title='A subtype marshals null for an empty allOf member and for unset arrays',
problem="""A subtype whose inline `allOf` member declares no properties marshals that member as a `null` key named after
the generated type, and marshals an unset inherited array as `null`. Neither key is in the input.""",
spec='d41.yml', cmd='swagger generate model -f d41.yml',
out="""models.UnmarshalSchema of {"kind":"BooleanSchema"}, marshalled back:
{"BooleanSchemaAllOf1":null,"enum":null,"kind":"BooleanSchema"}""",
expected='The value marshals back to `{"kind":"BooleanSchema"}`.',
workaround=None),

dict(id='D29', labels='enhancement,flatten,future/maybe', title='Full flatten generates an unused model for a shared response schema',
problem="""With `--with-flatten=full`, the inline schema of a shared response (`#/responses/Problem`) is generated once per
operation that uses it (`GetFooUnprocessableEntityBody`, `GetBarUnprocessableEntityBody`), and once more as
`ResponsesProblemSchema`, which nothing uses. The code builds; the extra model is dead code.""",
spec='d29.yml', cmd='swagger generate server --with-flatten=full -f d29.yml',
out="""models/get_bar_unprocessable_entity_body.go
models/get_foo_unprocessable_entity_body.go
models/responses_problem_schema.go   <- referenced nowhere""",
expected="No model is generated for a schema that no generated code uses.",
workaround="Add `--with-flatten=remove-unused` (with `--with-flatten=full`, in either order): the unused model is not generated, and the server builds."),

dict(id='D27', labels='enhancement,model,discriminator,v2', title='A subtype that declares its own, different discriminator does not build',
problem="""A subtype of a discriminated type can declare a discriminator of its own on another property (`Base` uses
`kind`, `Sub` uses `name`). The generated model does not build. A subtype that repeats the parent's discriminator
property is supported; a different property per level is not.""",
spec='d27.yaml', cmd='swagger generate model -f d27.yaml && go build ./...',
out="""models/sub.go:122:10: undefined: sub
models/sub.go:135:10: undefined: sub
models/sub.go:145:10: undefined: sub""",
expected="Either the model builds and dispatches on both properties, or generation stops with an error saying the construct is not supported.",
workaround="Use the same discriminator property at every level."),

dict(id='D37', labels='bug,model,flatten,v2', title='A type that refers to itself through inline allOf objects does not build',
problem="""When a definition refers to itself through inline objects (`Identifier.assigner` is an inline `allOf` whose
member has a property `identifier: {allOf: [{$ref: Identifier}]}`), the inline objects are rendered as nested struct
values, so `Identifier` contains itself. Go rejects the type. Full flatten hoists the inline objects and builds.""",
spec='d37.yml', cmd='swagger generate model -f d37.yml && go build ./...',
out="""models/identifier.go:17:6: invalid recursive type: Identifier refers to itself
models/identifier.go:50:24: m.Assigner undefined (type *Identifier has no field or method Assigner)""",
note="Also `testdata/bugs/1767/flatten.yaml`, which the codegen test config marks as a known failure of the minimal flatten.",
expected="A recursive reference renders as a pointer, whatever the flatten mode, and the model builds.",
workaround="Use `--with-flatten=full`: the model builds."),

dict(id='D14', labels='bug,CLI,discriminator', title='generate cli does not build with a discriminated type',
problem="""`generate cli` treats a discriminated type (rendered as a Go interface) as a struct: it builds composite
literals of the interface, takes pointers to it, and reads its properties as fields. Models, server and client build;
the cli does not.""",
spec='d14.yml', cmd='swagger generate cli -f d14.yml && go build ./...',
out="""cli/add_pet_operation.go: invalid composite literal type models.Pet (2)
cli/add_pet_operation.go: cannot use flagPetModel (variable of interface type models.Pet) as *models.Pet value in argument to retrieveModelPetFlags
cli/dog_model.go: m.Pet undefined (type *models.Dog has no field or method Pet)
cli/pet_model.go: m.Name undefined (type *models.Pet is pointer to interface, not interface)
cli/pet_model.go: m.PetType undefined (type *models.Pet is pointer to interface, not interface)""",
expected="The cli builds, and a flag or a JSON body can carry any subtype.",
workaround=None),

dict(id='D20a', labels='bug,CLI,defaults', title='generate cli: the default of an array parameter does not build',
problem="""For a query parameter of type array with a `default`, `generate cli` renders the default as `[]any{…}`
and assigns it to a `[]string` variable.""",
spec='cli-default.yml', cmd='swagger generate cli -f cli-default.yml && go build ./...',
out='cli/list_resources_operation.go:74:34: cannot use []any{…} (value of type []any) as []string value in variable declaration',
expected='The default renders with the element type: `[]string{"a", "b"}`.',
workaround=None),

dict(id='D20b', labels='bug,CLI,mangling', title='generate cli: flag registration functions of two operations clash',
problem="""`generate cli` names the flag registration function of a parameter by concatenating the operation and parameter
names. Operation `getMail` with parameter `labels` and operation `getMailLabels` both produce
`registerOperationOperationsGetMailLabelsParamFlags`, and the cli does not build.""",
spec='cli-clash.yml', cmd='swagger generate cli -f cli-clash.yml && go build ./...',
out="""cli/get_mail_operation.go:57:67: too many arguments in call to registerOperationOperationsGetMailLabelsParamFlags
cli/get_mail_operation.go:63:6: registerOperationOperationsGetMailLabelsParamFlags redeclared in this block
(3 errors)""",
expected="Function names are unique, and the cli builds.",
workaround=None),

dict(id='D20c', labels='bug,CLI', title='generate cli: operations tagged "formats" do not build',
problem="""Operations tagged `formats` go into a client package `formats`, which the cli imports as `formatsops` (the
name `formats` is taken). The response types are still written as `formats.<Op>OK`, so the cli does not build.""",
spec='cli-alias.yml', cmd='swagger generate cli -f cli-alias.yml && go build ./...',
out="""cli/formats_list_operation.go:60:52: undefined: formats
cli/formats_list_operation.go:65:26: undefined: formats""",
expected="Every reference to the client package uses its import alias, and the cli builds.",
workaround="Use another tag name."),
]

out=["# Draft issues: go-swagger defects (2026-12-27)", "",
"Status: draft, nothing opened. Each issue: problem, reduced spec, command, output on master e5e131b51, expected,",
"workaround (verified where given). Specs in [specs/](specs/). Generated by `issues.py`.", "",
"| ID | Labels | Title |", "|---|---|---|"]
for i in I: out.append(f"| {i['id']} | {i['labels']} | {i['title']} |")
for i in I:
    out += ["", "---", "", f"## {i['id']} — {i['title']}", "", "### Problem statement", "", i['problem'], "",
            "### Swagger specification", "", "```yaml", spec(i['spec']), "```", "",
            "### Steps to reproduce", "", "```sh", i['cmd'], "```", "", "```", i['out'], "```"]
    if i.get('note'): out += ["", i['note']]
    out += ["", "### Expected", "", i['expected']]
    if i.get('workaround'): out += ["", "### Workaround", "", i['workaround']]
open(os.path.join(H,'issues.md'),'w').write("\n".join(out)+"\n")
print(len(I), "issues")

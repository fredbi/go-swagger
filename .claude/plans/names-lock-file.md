> [!NOTE]
> Last revision: 2026-12-26 — ⛔ parked for v2, tracked in #3634 (#2515 closed). Work kept on branch `park/names-lock` (55f5a1776,
> local, not pushed), rebased onto master e7736060d on 2026-12-27.

# Names lock file

## Summary

Generated Go names move when the mangler or the naming rules change between releases (#2515: `MyEnumLovelyValue`
became `MyEnumLovelyDashValue`). A names lock file pins them. `generate` writes, on option, a side file that maps a
location in the spec to the Go name it picked. A later run reads it and reuses every name it holds.

The user's spec stays the only source; the lock file lives next to it, under version control. Its diff shows new,
changed and removed names in review. One lock serves every target (server, client, model, cli) of a spec.

This round covers models, operations, parameters, responses, headers, tags and the hoisted anonymous types. Enum
constants are out: a second round adds `x-enum-varnames`, then lock entries for enum values, and reviews the other
names that ignore `x-go-name`.

## Parked (2026-12-24)

Fred stopped the wiring: the flaw goes too deep for v0.x. Templates re-mangle `.Name` (577 `pascalize`-family calls),
so a name pinned in the data model still drifts when mangler options change (caps runs, extra initialisms; 1 in 20
sample names). Operations keep the raw `operationId` and the templates derive every Go name from it. A reliable lock
needs templates that print precomputed Go names: a v2 item. The pointers and the lock format stay good ideas.

Branch `park/names-lock` holds the walk pointer and `generator/internal/nameslock`, tested and lint clean. Rebase it
when v2 work starts. The pointer probe is on the branch too (078c209e7): `SWAGGER_PROBE_POINTERS=1 GOWORK=off go test -run TestProbeWalkPointers ./generator`.

## Context

Why not feed back a transformed spec (Fred's first idea, 2026-12-23): it makes a second spec that drifts from the one
users edit, bakes in today's flatten and in-memory rewrites (a newer generator would read the transformed forms, not
the originals), and leaks internal extensions such as `x-go-gen-location`.

Survey of the name sites (2026-12-23, 27 sites, table in [names-lock-file-sites.md](names-lock-file-sites.md)):

- **Already read `x-go-name`:** definition type names (computed in three places: `model.go` `GoName`/`makeGenSchema`,
  `types.go` `knownDefGoType`, `discriminators.go`), property fields (`resolvePropertyNames`), allOf members
  (`...AllOf{i}`), parameter fields (`resolveParameterNames`), response headers (`resolveHeaderNames`), tag packages
  (`analyzeTags`).
- **Do not read it:** operation names (`gatherOperations`, `opKey`); the hoisted types `makeNewStruct` creates
  (`...Items0`, `...Anon`, `{Name}Tuple{i}`, nested object properties, tuple fields `P0`); response and body schema
  types (`GetPetOKBody`, `GetPetBody`). A response's `x-go-name` replaces only the status part of `GetPetOK`.
- **Follow a root name:** everything derived from the operation name (`GetPetParams`, handlers, file names, CLI,
  unexported constants), and tag packages. Model hoisted types do **not** follow: `makeRefName()` uses the definition
  key, not its Go name.
- **No JSON pointer in `schemaGenContext`:** `sg.Path` is a Go expression for validation error paths.
  `pointerTo` (`diagnostics.go`) already builds escaped pointers for diagnostics. Not every builder goes through the
  analyzed spec, so the generator carries its own pointer whatever analysis exports.
- **Explicit names are never deconflicted** (`memberNames.resolve`): a pinned name that clashes with a generated method
  (`Payload`, `Code`) fails to compile. Today the clash is only reported.
- **Flatten:** runs once, in `internal/specs/analyzer.go`. With minimal flatten and local `$ref`s, a location in the
  flattened spec is the location in the user's spec. Remote `$ref`s are imported under new names, and full flatten
  moves inline schemas to `/definitions`. `go-openapi/analysis` (v1.0.5) records the origin in its private flatten
  context (`newRef.path`, `newRef.key`, `resolved`), but `Flatten` returns only an error. `Spec.allSchemas` keys every
  schema by `#` + pointer, also private.

## Trajectory

1. ✅ Settle the design (appendix A).
2. ✅ Track the pointer of what is being walked: `schemaGenContext` in models, and the operation builders for
   parameters and responses.
3. ⛔ Read side: apply the lock (parked for v2, see above).
   1. Inject `x-go-name` in memory, at each locked pointer of the analyzed spec, for the sites that read it.
   2. Add a name override at the sites that do not: operations, full response names, body and response schemas,
      hoisted types.
4. 📝 Write side: record every emitted name with its key, merge into the file, write it sorted.
5. 📝 Diagnostics: lock name against `x-go-name` (error), stale entry (warning), clash (warning).
6. 🏁 Tests: lock round trip on the kitchen-sink fixtures (write, regenerate with a changed mangler, same output),
   server then client on one lock, stale entries, clashes, remote `$ref`, full flatten.
7. 📚 Docs: usage page, a migration note, playground `flags.json`.
8. 📝 Second round: `x-enum-varnames`, enum values in the lock, other names that ignore `x-go-name`.

## Actions

### Round 1 (⛔ parked, was v0.39.0)

1. ✅ `schemaGenContext.pointer`: set it for definitions, properties, items, tuple items, additionalProperties,
   additionalItems, allOf members, body parameters and response schemas. The operation builders carry the operation
   pointer down to parameters, responses and headers. Keys are locations in the flattened spec.
2. 📝 One lookup, `lock.Name(key, computed) string`, called where each name is first computed. The injection of
   `x-go-name` is enough for the sites that read it; the others call the lookup directly.
3. 📝 Operation names: honor the lock at `gatherOperations`. Check that `RenameOperation` and duplicate handling keep a
   pinned name.
4. 📝 Response type names: pin the full name (`GetPetOK`), not only the status part.
5. 📝 Hoisted types: pin each `makeNewStruct` name, and nested ones under it.
6. 📝 Writer: collect `(key, name)` during the build of the data model (sequential, so no race with `--parallel`),
   merge with the entries read, write once at the end. YAML through `github.com/go-openapi/go-yaml`.
7. 📝 Diagnostics:
   - lock name differs from the spec's `x-go-name`: error, stop. Message: "x-go-name has changed: update your lock
     file", with the key and both names;
   - entry whose location no longer exists: warning, entry ignored;
   - pinned name clashes with a generated member: warning (code may not compile).
8. 📝 Flags on `generate server|client|model|cli`: `--names-lock FILE`, `--write-names-lock`. Update the usage docs
   and `flags.json`.
9. 🏁 Fixture and sabotage runs; regen diff on all fixtures with an empty lock (no change expected).
10. 📚 Usage page and migration note.

### Round 2

1. 📝 `x-enum-varnames` on enums: constant names from the spec.
2. 📝 Lock entries for enum values: `/definitions/MyType/enum/0`.
3. 🔍 Inspect the other names that do not abide by `x-go-name` today, and bring them under the lock.

### Later

1. 📝 `--check-names-lock`: fail when a name would change (CI).
2. 🔍 Origin keys for remote `$ref`s and full flatten, if users hit the limit (appendix B).

## Achievements

1. ✅ Design settled (2026-12-23).
2. ✅ Walk pointer (2026-12-23, parked on `park/names-lock`) ⭐⭐
   - `schemaGenContext.pointer`, `at()`, `propertyPointer()`; branch constructors append their token; `makeNewStruct`
     takes the pointer of the inline schema it hoists; the anonymous tuple maps `P{i}` to `/items/{i}`
     (`propertyPointers`); the `$ref` alias branch keeps the parent pointer.
   - Operations: `codeGenOpBuilder.pointer()`, `responsePointer(code)`, `paramPointer(in, name)`; `buildOperationSchema`
     takes the pointer of the body or response schema.
   - Probe (`TestProbeWalkPointers` on `park/names-lock`): server generation on 387 specs of
     `testdata/codegen` and `testdata/bugs`, 31042 pointers, all resolve in the minimally flattened spec except
     implicit `additionalProperties` (5, see appendix C) and the invalid 342 fixture. Found D30 (pre-existing panic).
3. ✅ Package `generator/internal/nameslock` (2026-12-23, parked on `park/names-lock`) ⭐⭐
   - `Lock` (`Load`, `Name`, `Entries`, `Len`), `Kind` (`Type`, `Field`, `Operation`, `Package` = the file sections),
     `Recorder` (mutex, keeps the first name of a key), `Merge(lock, run, drop)`, `Write(path, version, lock)`.
   - `Resolves(root, key)`: stale check on the generic JSON of the flattened spec; parameter keys, implicit
     `additionalProperties`.
   - go-openapi/go-yaml: sorted keys, sections in struct order; strict read (`codec.DisallowUnknownField`); empty names
     rejected; mode 0644 like generated code. Tests: round trip with golden text, merge, concurrent record, resolve;
     92.6% coverage, lint clean.

## Appendix A: decisions (2026-12-23)

1. **Keys.** Locations in the flattened spec, tracked by the generator while it walks models and operations. No
   analysis change: an exported origin map can be large, and not every builder reads the analyzed spec anyway. With
   minimal flatten and local `$ref`s, the keys equal locations in the user's spec. Parameters key on `in` and `name` (`/paths/~1pets/get/parameters/query/limit`),
   because `ParamsFor` merges path-level parameters and loses the index.
2. **Flags.** `--names-lock FILE` reads the file when it exists; `--write-names-lock` writes it back with every name of
   the run (pinned and new). `--check-names-lock` later.
3. **Format.** YAML with `github.com/go-openapi/go-yaml` (not go-yaml/v3), a header comment with the generator
   version, then one section per kind of name: `types`, `fields`, `operations`, `packages`. Each section is a sorted
   `key: Name` map. Kinds are needed because one pointer can carry two names (appendix C.1). Agreed 2026-12-23.
4. **One lock per spec**, reused by every target. A write merges the run's entries into the file.
5. **Stale entries:** warning diagnostic, entry ignored. On write they drop out. "Stale" means the location does not
   resolve in the spec: an entry the run did not visit (operations during `generate model`) stays.
6. **Clashes** with generated members stay warnings. A lock name that differs from the spec's `x-go-name` is an error
   and stops generation: "x-go-name has changed: update your lock file".
7. **Scope.** `--name` covers the app name. File names, CLI names and unexported constants derive from locked names.
   Enums and the other names that ignore `x-go-name`: round 2.

## Appendix B: known limit

Remote `$ref`s and full flatten key on the location analysis gives them (`/definitions/getPetOKBody`, imported
definition names). The lock holds while analysis names them the same way. If analysis renames them, the old entries go
stale (warning) and those Go names can move. Document it on the usage page.

## Appendix C: findings from the walk probe (2026-12-23)

1. **One pointer, two names.** A property with an inline object carries the field name (`Tags`) and the hoisted type
   name (`PetTags`) at the same pointer. Same for tuple members (`P0` and `...Items0`) and inline allOf members.
   A flat `pointer: Name` file cannot hold both: the format has sections by kind (appendix A.3).
2. **Implicit `additionalProperties`.** `x-go-map: true`, or an object with no properties, gets a map value or a
   `{Name}AdditionalProperties` field at `.../additionalProperties`, a location the spec never writes. The stale check
   accepts a key whose last token is `additionalProperties` when its parent resolves.

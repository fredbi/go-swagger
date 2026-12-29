> [!NOTE]
> **Archived 2026-12-13** — done for YAML, not as planned: duplicate keys are rejected by default (`72f2265b5`), with `--allow-duplicate-keys` and `--yaml11` to go back (`9473331f7`). The steps below were never updated. Open: a JSON spec with a repeated key still passes `validate` (checked 2026-12-13). The testify steps (1, 4) were not checked.
> Last revision: 2026-12-11 — plan written; scheduled for later this month (after the current v0.38.0 items)

# YAML duplicate keys (#1464): move the spec loader to go-openapi/go-yaml

## Summary

#1464: a spec with a duplicate YAML key passes `swagger validate`. The loader decodes YAML with `go.yaml.in/v3` into a
`yaml.Node`, and v3 does not reject repeated keys at that level. We will not adopt `go.yaml.in/v4`: the go-openapi
ecosystem moves to `go-openapi/go-yaml` instead. Its `ToJSON` keeps the order of keys and follows YAML 1.2 strictly.

The fix is a chain of upgrades across go-openapi libraries, ending with a spec loader that keeps key order and no
longer uses yaml v3. go-swagger then gets an opt-in flag to reject duplicate keys. The default keeps accepting them,
so no existing spec breaks.

## Context

* Triage verdict (2026-12-09): still passes on master. `swag/yamlutils` decodes into `yaml.Node`; repeated keys in a
  mapping node go through. A JSON spec with duplicate keys needs a token scan as well.
* Today's YAML path: `swag/loading` reads the document, `swag/yamlutils` turns YAML into JSON (`YAMLToJSON`), keeping
  key order with its own ordered-map types.
* `go-openapi/go-yaml`: our YAML library. Its `ToJSON` keeps key order and is strict YAML 1.2 by default (a
  duplicate key is an error). Options are needed to accept YAML 1.1 and duplicate keys, so the loader can stay
  lenient by default.
* `go-openapi/testify/v2`: has opt-in YAML assertions through `go.yaml.in/v3` (an `enable` package keeps the dependency
  out of the default build).
* `swag/jsonutils` test fixtures compare JSON with key order, not only semantically. testify could own that assertion.

## Trajectory

1. 📝 `go-openapi/testify/v2`
   * Keep the opt-in `go.yaml.in/v3` dependency for the existing YAML assertions.
   * Add a new `enable` package for the same assertions based on `go-openapi/go-yaml`.
   * 🔍 Take over the "JSON equal with key order" assertion now in `swag/jsonutils` fixture tests (see 4).
2. 📝 `go-openapi/go-yaml`: `ToJSON` options to accept YAML 1.1 and to accept duplicate keys (needed by step 3 to stay
   lenient by default). Check whether they exist before starting.
3. 📝 `swag/loading`: load YAML with go-yaml `ToJSON` (key order kept, strict YAML 1.2), with new options for YAML 1.1
   and duplicate keys.
4. 📝 `swag/yamlutils`: use `ToJSON`. Most of `yamlutils` can probably shrink to aliases or wrappers over go-yaml.
   * 🏁 `swag/jsonutils` fixtures harness: hand the key-order equality over to testify/v2 (step 1).
5. 📝 Release testify, go-yaml, swag; bump them in `loads`, `spec`, `analysis`, `validate` as needed. At this point the
   spec loader keeps key order and no longer uses yaml v3.
6. 📝 go-swagger
   * Bump the dependencies.
   * New option, e.g. `--disallow-duplicate-keys` (name to settle), on `validate` and the `generate` commands, wired to
     the loader option. Default: allow, as today.
   * 🔍 JSON specs: duplicate keys in JSON need a token scan; decide whether the same flag covers JSON.
   * 🏁 Fixture with a duplicate key: accepted by default, rejected with the flag (message names the key and line).
   * 📚 Docs: the flag; YAML 1.2 vs 1.1 notes if loading behaviour changes.
   * Close #1464.

## Actions

1. 📝 Later this month (Fred, 2026-12-11): start with testify/v2 (step 1) and the go-yaml options check (step 2).

## Achievements

(none yet)

## Appendix: open points

* 🔍 YAML 1.1 vs 1.2: strict 1.2 changes how `yes`/`no`/`on`/`off` and some numbers decode. Specs relying on 1.1
  scalars must keep loading by default: the YAML 1.1 option has to be the loader default, or the change needs a release
  note.
* 🔍 Order of keys: once the loader keeps order end to end, check what changes in generated code (`x-order`, property
  order, embedded spec) — a regen-diff over `hack/codegen-testdata.yaml` and the examples.

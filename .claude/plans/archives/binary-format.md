> [!NOTE]
> **Archived 2026-12-13** — done, released with v0.38.0. Left, not a `binary` issue: runtime `Request.GetPath()` does not escape path parameters (not checked).
> Last revision: 2026-12-11 — all steps committed (6ea39a4ca, 5d535247d, 64792ff81, 0ab9a70e9); left: release notes

# Binary format (#1863)

## Summary

go-swagger maps `type: string, format: binary` to a stream (`io.ReadCloser`, `io.Writer` for client responses) wherever
it appears. A stream only works where the HTTP message carries raw bytes: a body or a response. Everywhere else
(path, query, header, formData, response header, array items, model properties), the generated code does not compile
or rejects every value. This is a correctness fix: the spec allows `binary` in all these places.

Decisions (Fred, 2026-12-10):

* the stream stays the default where it can work (body and response schemas, inline or by `$ref`);
* everywhere else, `binary` maps to a new `strfmt.Binary` type (formData included: the 2019 idea of a stream there
  was wrong);
* `x-go-type` downgrades a stream to a plain type, e.g. `x-go-type: {type: string}`: it does not work today and must
  be fixed;
* `x-go-file: true` upgrades a formData `string` parameter to `type: file`, for specs converted from OpenAPI 3 (which
  has no `file` type and writes uploads as `string`/`binary`). `x-go-type: io.Reader` rejected: more wiring, less
  clear;
* formData `binary` values are read from form values only (strict), like every other string parameter.

## Context

### What fails today (probe on `release-v038`, 2026-12-10)

Spec: `binary` in path, query, query array, header, formData (single, required, array), response header, model
property, body and response schema; plus a `type: file` part.

| Where | Server | Client |
|---|---|---|
| path, query, header | compiles; every value fails with 400: `formats.Parse("binary", raw)` and no `binary` format in `strfmt` | `o.P.String undefined`, `cannot indirect o.Q` |
| query array, formData (single, array) | same 400 | `frF.String undefined` |
| response header | `o.XR.String undefined` | — |
| url builder | `undefined: io` | — |
| model property | `json.Unmarshal`: `cannot unmarshal string into ... io.ReadCloser` | same |
| body, response schema, `type: file` | works | works |

`x-go-type: {type: string}` without `import` on a body schema, a response schema or a definition: generates
`models.string` (does not compile); the client keeps `Payload io.Writer` for an inline response schema.

Old branch `fix-1863` (2019, bb60ffb87): unresolved conflict markers committed, idea only (stream in formData, string
elsewhere). Superseded.

### `binary` vs `byte`

The spec separates them by what travels on the wire: `byte` is base64 text (`strfmt.Base64` decodes it); `binary` is
the octets themselves. The transport sets which octets survive:

| Where | Transport encoding | Octets that survive |
|---|---|---|
| path, query, urlencoded form | percent-encoding (`net/url` encodes, `net/http` decodes) | all |
| multipart part | none, raw part body | all |
| header | none (RFC 9110: VCHAR, SP, HTAB, obs-text) | no control characters |
| JSON property | none, JSON strings are Unicode | valid UTF-8 only |

So `strfmt.Binary` takes the octets as the transport decoded them, and never base64-decodes. In JSON, arbitrary
octets need `byte`.

## Trajectory

1. ✅ `strfmt.Binary` (go-openapi/strfmt), merged upstream as 89d4eaa (strfmt#337), pinned in go-swagger by 6ea39a4ca (carries `* closes #1863`)
   * Worktree `strfmt/.worktrees/binary`, branch `feat/binary-format` from master (ae325bb).
   * `binary.go`: `type Binary []byte`; `MarshalText` / `UnmarshalText` copy the octets (never base64);
     `String()`; `MarshalJSON` errors (wraps `ErrFormat`, names the byte format) on invalid UTF-8; `UnmarshalJSON`
     from a JSON string; `Scan` from `[]byte` or `string`, `Value` as `[]byte`; `DeepCopy` copies the octets.
   * No BSON marshaler: `bsonlite` only writes strings, and invalid UTF-8 is invalid BSON; without one, the Mongo
     driver encodes a `[]byte` kind as native BSON binary.
   * `register.go`: `binary`, validator accepts any string. `conv.Binary` / `conv.BinaryValue`.
   * `fuzz_test.go`: corpus + appended last to the `misc` bucket (selector indices of saved corpus files unchanged).
     `TestFuzzFormatCoverage` requires both. 20s `FuzzMisc`: clean.
   * README: `binary` described.
   * 2026-12-11 review: Fred added `Bytes()`; added `PathEscape` / `QueryEscape` and `UnescapePath` / `UnescapeQuery`
     (wrap `ErrFormat`, leave the value unchanged on error), for users outside the runtime binders.
   * 🏁 `TestFormatBinary` (copy semantics, no base64, registry `Parse` → `*Binary`, JSON UTF-8 round trip and
     refusal, Scan/Value, DeepCopy), `TestBinaryValue`. `go test -race work ./...` and lint clean.
2. ✅ Generator: decide `binary` once, in type resolution — 64792ff81 (+ harness pin 5d535247d), 2026-12-11
   * `formats.go`: `binary` → `strfmt.Binary` (custom formatter). `type: file` uses its own `ioReadCloser` constant.
   * `typeResolver.streamBinary`: set by `buildOperationSchema(..., streamable)` (only `MakeBodyParameter` and
     `MakeResponse`) when `isBinaryStream` holds: string/binary inline or via local `$ref`s, no `x-go-type` on the way.
     A string has no children, so the flag cannot reach nested schemas. `resolveSchemaRef` keeps `io.ReadCloser`
     instead of the definition name under the flag.
   * `simpleResolvedType` never streams. New `IsBinary` flag next to `IsBase64` in every validation guard (8 template
     spots, 4 Go spots): no `FormatOf` on binary (the validator accepts anything). Decided to follow the existing
     "no validations for binary" expectations instead of keeping FormatOf for custom registries.
   * Found: `schemaValidations` copied min/maxLength/pattern/enum before `guardFormatConflicts` cleared them (the old
     stream branch hid it). Now cleared there too, silently.
   * Kept: `x-go-type` on binary with no `hints.kind` = stream (documented in the external-types example fixture).
   * Template "dead branch" cleanup ⛔: not dead — `type: file` formData params are simple params with `IsStream`.
   * 🏁 `TestBinaryFormat_Contract` (every position); harness `binary_format_1863` server + client: `\xff\x00` in
     path/query/form, `+` decoded per location, header, both stream echoes, model JSON, required binary property.
     Broken-expectation runs fail in both programs; baseline output does not compile.
   * 🛠️ `gentest.GoModTidy` pins go-openapi modules at the test binary's versions (strfmt pseudo-version needed).
     Separate commit.
   * 📚 `models/mapping.md`: table row + "Binary data" section.
   * Existing expectations updated: pointer table, #340 ImageTar, #2273 formData (asserted the panicking
     `*io.ReadCloser`), itching and guard-formats fixtures.
3. ✅ `x-go-type` with a builtin type (fa8d9410c, 2026-12-10)
   * `goident.IsBuiltinType`: allowlist of predeclared basic types + `[]byte` (`any`, `error`, other composites
     rejected). `hasExternalType` accepts it next to `IsQualifiedType`.
   * `resolveExternalType`: builtin with no import → no package, no alias; default hints `kind: primitive` (so a
     `binary` format no longer makes it a stream) and `noValidation: true`. Given hints win. A builtin name with an
     import keeps the import.
   * 🏁 `TestResolveExternalType_Builtin`, `TestIsBuiltinType` (injection payloads); harness
     `x_go_type_builtin_1863` server and client: `\xff\x00a` echoed as `string` and `[]byte`, a JSON model with
     `string`/`int32` properties. Old resolver: does not compile (`m.Count.Validate undefined`).
   * Docs: "Use a builtin type" in `models/external-types.md`.
3b. ✅ `x-go-file: true` — 0ab9a70e9 (2026-12-11)
   * `applyGoFile` (operation_helpers.go), called first in `paramFlags.handleParameter`: on a copy of the
     `spec.Parameter`, formData string → `type: file`, format cleared. So `hasFileParams` / `hasFormValueParams` and
     `x-go-server-streaming` all see a file. Embedded spec keeps `type: string`.
   * Non-bool value: error. `false`: no-op. Outside a formData string: warning, ignored. Array: error.
   * 🏁 `TestApplyGoFile`; harness `x_go_file_1863` server + client (multipart file part with `\xff\x00`, filename,
     a `strfmt.Binary` note field; missing required file → 400 from `runtime.BindFormFile`, existing runtime
     behaviour). Both programs fail to compile with `applyGoFile` disabled.
   * 📚 handlers.md "File uploads from a converted OpenAPI 3 spec"; mapping.md points to it.
4. 🏁 Tests
   * Fixture `testdata/bugs/1863/`: the probe spec (every position) + the `x-go-type` spec.
   * Server and client build in `TestGenerateAndTest`; behaviour tests:
     * server binds `?q=%FF%00a`, a path segment, a header, an urlencoded and a multipart field, to the same octets;
     * client sends them back percent-encoded, round-trip equal;
     * model property: UTF-8 round-trips, invalid UTF-8 fails with a clear error;
     * `x-go-type: string` body and response: plain string end to end.
   * Non-vacuous: run each behaviour test against today's generator first.
5. 📚 Docs and release notes
   * Data types page: `binary` by position, `binary` vs `byte`, the `x-go-type` downgrade.
   * Release notes: model properties `io.ReadCloser` → `strfmt.Binary` (breaking for code using the field);
     simple parameters now `strfmt.Binary`.

## Actions

1. 📝 Write `strfmt.Binary` in a strfmt worktree; review with Fred before the go-swagger side.
2. 📝 Generator mapping + templates, with the fixture.
3. ✅ `x-go-type` builtin fix (fa8d9410c).
3b. ✅ `x-go-file: true` (0ab9a70e9).
4. 📝 Docs, release notes, close #1863 (and answer the 2021/2022 client reports on it).

## Achievements

_None yet._

## Appendix: open points

* ✅ go-openapi/runtime needs no change (checked 2026-12-10): the generated client passes strings, and the client
  request escapes each kind for any octet: path `url.PathEscape` (`/` → `%2F`), query and urlencoded form
  `url.Values.Encode`, multipart `WriteField` raw. The server router matches on `r.URL.EscapedPath()` and
  `url.PathUnescape`s each parameter (`router.go`), so `%2F` stays in its segment. Only strfmt changes (register
  `binary`), which also fixes the runtime's untyped binder.
* ✅ Headers: a control character goes into the header map unchecked; `net/http`'s `Transport` fails the request
  with `invalid header field value`. Clear enough: no client validation.
* 🔍 runtime `Request.GetPath()` substitutes path parameters without escaping, unlike the URL builder. Check who
  uses it (auth writers, logging) before calling it a defect; not a `binary` issue.
* ✅ A definition `type: string, format: binary` used both as a body and as a property: settled by step 2. The
  definition is `strfmt.Binary`; at a body or response, the `$ref` resolves to the stream instead of the named type.
* ✅ formData: `type: file` unaffected (`simpleResolvedType` returns on `file` before any format: `io.ReadCloser`,
  `BindFormFile` / `SetFileParam`). `string`/`binary` → `strfmt.Binary`, bound as a form value (server `Form.Value`
  then `formats.Parse("binary", …)`; client `SetFormParam(name, v.String())`, a part without filename in multipart).
  Arrays (`multi`) → `[]strfmt.Binary`.
* ✅ formData `binary` sent as a file part (`curl -F f=@x`): strict (Fred, 2026-12-10). The runtime already covers
  the reverse case (`runtime.FormFile` takes a `type: file` sent as a urlencoded value); the mirror (a value sent as
  a file part) would be new runtime logic in two binders (generated `runtime.Values(r.Form)`, untyped
  `middleware/parameter.go`). `x-go-file: true` covers the real case instead.
* ❌ Breaking for code that uses an `io.ReadCloser` model property: compiled, never unmarshaled. Release notes.

## Appendix: drafted strfmt commit message

```
feat(binary): add Binary for the binary format

Binary ([]byte) holds the octets of an OpenAPI "binary" value as the
transport delivers them: percent-decoded from a URL or urlencoded form,
raw from a multipart part. Text marshaling copies the bytes; it never
decodes base64, which is the byte format (Base64).

MarshalJSON returns an error wrapping ErrFormat for invalid UTF-8,
which json.Marshal would otherwise replace with U+FFFD. Scan and Value
use []byte. There is no BSON marshaler: the driver encodes a []byte as
BSON binary.

PathEscape and QueryEscape percent-encode the octets for a URL path
segment or a query/form value; UnescapePath and UnescapeQuery decode
them, and reject a malformed escape with ErrFormat. They differ on '+',
as net/url does.

Binary is registered as "binary", so Default.Parse("binary", s) returns
a *Binary. conv.Binary and conv.BinaryValue are added.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

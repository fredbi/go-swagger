> [!NOTE]
> **Archived 2026-12-13** — done. Issues are closed, fixed on `release-v038`, or moved by [issue-triage-v2.md](../issue-triage-v2.md). Here `future/maybe` means today's `v2` label.
> Last revision: 2026-12-09 — your review folded in (decisions at the end).
> 2026-12-09 — every issue read; 15 checked with a repro against master `c774dd141` (runtime v0.33.6).
> Nothing posted to GitHub: posting is on hold until you say so.

# v0.38.0 issue triage

Companion to [release-v0380.md](../release-v0380.md), step 4. Scope: the 52 open issues without `future/maybe`.
Repros live in the session scratchpad (`repro/<number>/`); they can be wiped, the evidence below is enough to rebuild.

Result: **12 close**, **18 keep for v0.38** (6 auth, 1 packaging), **20 move to v2**, **2 still to check**.
To open: N1 (new defect), a runtime issue linked from #1787, a `future/maybe` issue split from #2692.

## 1. Close (12)

Draft comments are short; adjust before posting.

| # | Title | Why | Draft comment / condition |
|---|-------|-----|---------------------------|
| 1833 | non-alphanumeric enum values do not compile | ✅ fixed: `=`, `<`, `>`, `\!` give `FilterFilterEqual`, `...LessThan`, `...GreaterThan`, `...BackslashBang`; builds | "Fixed on master by the new name mangler: symbols get spelled-out names (`Equal`, `LessThan`, ...). Ships in v0.37." |
| 2617 | CLI: no flags for array path params | ✅ fixed in v0.28.0 (`8c2ca1bc4`); `--report_ids a,b,c` sends `/delete/a%2Cb%2Cc` | "Fixed in v0.28.0: array path params get a slice flag, joined per `collectionFormat`." |
| 1942 | enum constants inside arrays | ✅ fixed: `MyObjectColorsItemsCyan` generated, builds. Arrays of arrays: see N1 | "Works on master: string enums under `items` get `<Model><Prop>Items<Value>` constants." |
| 1361 | custom templates lose imports depending on file order | the new formatter (`codegen/formatting`) no longer resolves imports from sibling files | close after regenerating the reporter's case once — ✅ closed by Fred 2026-12-11 |
| 477 | swagger.json always at root | runtime v0.33.6 `docui.WithSpecURL` + `api.Middleware` moves it | close after (a) a test in go-swagger that moves the spec path on a generated server and (b) fixing `use-cases/docgen/_index.md:84`, which says it can't move — ⏳ close after the merge of `release-v038` |
| 1813 | "target must reside inside $GOPATH/src" | dup of #1680 (closed 2026-12-07) | close when the `go mod init` integration (codegen `genapp.InitModule`) lands; it closes this family — ✅ closed by Fred 2026-12-11 |
| 2451 | int enums get no constants | dup of #1672 (`future/maybe`); still no constants on master | "Tracked in #1672." |
| 2287 | `additionalProperties: true` not a map | dup of #1450 (v2, breaking change) | "Tracked in #1450." |
| 2056 | required fields as pointers | wontfix since 2019; pointer model is a v2 rethink | "Pointers for required fields are deliberate (absent vs zero). The pointer model is being reconsidered for v2." |
| 2692 | custom code in generated CLI | the v0.x answer is custom templates | "Use custom templates (`--template-dir`) to change the generated CLI." Before closing, open a `future/maybe` issue: codegen hooks in general (not CLI-only) and `type: file` taking a file path in the CLI |
| 2777 | UI and annotations (2022), retagged `generate spec` | no spec, no version, stale | "Closing as stale. If you still hit this on v0.37, open a new issue with the generated spec." |
| 2099 | HTTPS as default `--default-scheme` | already supported by an option | "Use `--default-scheme https`. Changing the default would break existing clients." |

## 2. Keep for v0.38 (18)

### 2.1 Auth stream (plan step 1)

| # | Title | Note |
|---|-------|------|
| 3111 | cookie session + bearer | client done in runtime master; server via cookie `APIKeyAuth` + doc recipe |
| 2891 | OAuth2 client credentials | client done in runtime master; Swagger UI part ⛔ |
| 2070 | context in authenticator | `builder.gotmpl` exposes `*Ctx` authenticators |
| 2647 | `WWW-Authenticate` on 401 | runtime addition, found by the server auth prototype |
| 2877 | mTLS per method | 🔍 doc recipe (middleware), then close |
| 1379 | TLS key password | 🔍 design in [tls-key-passphrase.md](tls-key-passphrase.md) (2026-12-13; was: likely doc + close) |

Also in this stream (no issue): an OAuth2 authorization code flow helper fed with the spec's parameters
(`authorizationUrl`, `tokenUrl`, scopes), for client and server. Client side stays an example for now (runtime
`docs/examples/client/authcode`).

### 2.2 Packaging (plan step 2)

| # | Title | Note |
|---|-------|------|
| 2446 | deb for arm64 | packages already built; push them to CloudSmith |

Also: apk package, and publishing the docker images to Docker Hub for visibility (no issue for either).

### 2.3 Defects: generated code panics or does not compile — all in v0.38

Policy so far: before v2, fix what does not compile or crashes. Each one is tricky; there are few.

| # | Title | Finding | Size |
|---|-------|---------|------|
| 1858 | paths differing by a trailing slash | ❌ generated server **panics at startup** (`analysis.(*Spec).SafeParamsFor` nil deref). The runtime deliberately treats `/a` and `/a/` as one route, so the spec can't be served as written whatever we generate. Fix: reject at codegen time (and warn in `swagger validate`) naming both paths. Same family as defects plan item 4 (C.3 op-name collision) | S — revised 2026-12-11: not unservable. Cleaning dates from #899 (2017, leniency for `/a/` routes); different methods merge fine once analysis `SafeParamsFor` has a nil guard. Plan: guard + fixture; same-method conflict → codegen error; full support → v2 — ✅ 2026-12-11: analysis#273 pinned (197fd8e2e, closes), same-route error e1ceafdfe, fixture b8a9fbd7e |
| 1863 | `format: binary` param does not compile | server builds now but binding always fails (`formats.Parse("binary")`: no such format); **client does not compile** (`frFileName.String undefined`). `formats.go:149` maps binary to `io.ReadCloser` for every non-body param. Fix: treat formData binary like `type: file`, or map to `[]byte` | M |
| N1 | (new) enum in array of arrays | ✅ a12315a9f + params fixture 7b3c32db2 (2026-12-11): ItemsEnum + ItemsEnumSchema carried through nested arrays; was: ❌ `m.validateGridItemsEnum undefined`: `schemavalidator.gotmpl` (~l.871) emits the enum helper for one items level, calls it at the nested one. Open a new issue | S–M |

### 2.4 Other defects and small features — candidates, short list not picked yet

| # | Title | Finding | Size |
|---|-------|---------|------|
| 2612 | markdown anchors | ✅ in. `<span id>` in headings; Hugo's default strips raw HTML, operation links break (`#get-user` vs `get-user-getuser`). Fix: declare anchors the proper way, heading slugs matching links. Same move: Hugo-compatible doc generation (several pages, front matter, maybe shortcodes) | S + M |
| 1787 | TextConsumer error for `*[]*models.X` | stays open. Server sends JSON as `text/plain`; workaround `Consumers[runtime.TextMime] = runtime.JSONConsumer()`. Open a linked runtime issue: the error must name the response content type | S (runtime) |
| 1464 | duplicate YAML key passes validate | still passes. `swag/yamlutils` decodes into `yaml.Node`, which yaml.v3 does not check. Fix in swag: reject repeated keys in mapping nodes (S); JSON needs a token scan (M) | S — 📝 own plan: [yaml-duplicate-keys.md](yaml-duplicate-keys.md) |
| 2309 | `Validate` on server param structs | still missing. PR #2387 stale (touches removed `bindata.go`), #2439 closed. Add exported `Validate(strfmt.Registry)` calling the `validateX` helpers; close #2387 with credit | M — ⛔ v0.38.0 (2026-12-11): params can't validate themselves, required is checked on the raw request; v2 core types (undefined/null/zero) fix it, see `codegen-quirks.md` G5, G6. PR #2387 assessed: not rebasable, `Required` rejects `0`/`false`, file check drains the upload, no `ContextValidate`. Fred labels and closes |
| 2635 | `required` leaks into additionalProperties values | valid bug (2023). Not re-run | 🔍 S–M |
| 3526 | "would regeneration change files" | agreed scope on the issue: `server` subcommand first, report diff. Fits the `genapp` switch (render to memory) | M |
| 2797 | `complete -C swagger swagger` | casualjim approved 2022; go-flags supports it | S |
| 2132 | `swagger serve` reload on change | watch the file, reload the doc | S |
| 3275 | codescan: required without annotation | no smart rule found. Option: opt-in "a field without `omitempty` is required" (now in go-openapi/codescan) | 🔍 S |

Not an issue, but in v0.38: rewrite go-swagger logging so codegen collects diagnostics the way codescan does, with
colorized output. The playground needs it to show codegen diagnostics.

## 3. Move to v2 — label `future/maybe` (20)

Model issues our data model can't fit: advanced polymorphism, defaults, advanced `allOf`, nullable vs empty.

* Pointers and nullability (see `codegen-quirks.md`): 2166, 1601
* Composition, maps, polymorphism: 2269, 1904, 1450, 1276, 1914, 1757, 1736, 1912, 1879
* `$ref` siblings: 2543 — JSON Schema 2020 allows keywords next to `$ref`, which changes the answer ("use `allOf`")
* Model API: 2022 (func accessors), 2129 (deepcopy), 2999 (client: body before headers), 2780 (reuse another
  server's models/operations)
* Diagnostics: 1921 (content-type error, see 1787), 1308 (`log.Fatal` on bad spec)
* 2077 — optional `Validate()`: the reporter wants back the opt-out that early versions had. We keep validation
  mandatory in v0.x. (Workaround: redefine the `schemavalidator` template with a comment-only body.)
* 1393 — property defaults not applied on unmarshal (only a schema-level `default` is). Tied to the pointer model.

## 4. Still to check (2)

| # | Title | What to do |
|---|-------|------------|
| 2469 | `$ref` resolution differs flatten/validate | on linux, validate and flatten both reject the reporter's spec (`paths/test.yaml` refs `models/Error.yaml` → `paths/models/...`) and both accept `../models/...`. Retest with care before closing: Windows (native and docker `-v %CD%/../:/app`), the v0.37 binary, and the `--restricted`/`--rooted` work |
| 2670 | `?q=` binds as absent | still reproduces: no type check (`?n=` → 200, `?n=abc` → 422), no `minLength`, default replaces an empty value; `allowEmptyValue` does not help. Cause: `if raw == "" { return nil }` in `parameter.gotmpl` (~l.644) and runtime `middleware/parameter.go:303`. Decide after looking at how the runtime should bind empty values; an opt-in for `allowEmptyValue: true` would be S |

## Decisions (2026-12-09)

* ✅ Section 2.3 is in v0.38.
* ✅ #2612 is in, together with Hugo-compatible markdown doc generation. The rest of 2.4 is still to pick.
* ✅ #2077 → `future/maybe`: no return to opt-in validation in v0.x.
* ✅ #1393 → v2. #2670 → still to check, depends on runtime binding.
* ✅ #1787 stays open, with a linked runtime issue.
* ✅ No posting, closing, relabelling or new issues for now.
* ✅ Area labels: 12 of the 20 v2 issues already carry one. When relabelling, consider adding one to the other 8:
  1736 (flatten naming), 1879 (`additionalProperties`), 1912 and 2780 (`external types`), 2022 and 2129 (model API;
  drop `good first issue` from 2129), 2077 (validator), 2999 (client response shape).

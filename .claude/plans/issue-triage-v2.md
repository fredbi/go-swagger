> [!NOTE]
> Last revision: 2026-12-22 — open v0.39 issues left: 6 enum (#2956, #2515, #2292, #1672, #1328, #861), 2 strfmt (#972, #732),
> #3607 (CI race test killed). Next session: #2956 first, then one enum plan for the other five. #2515, #1328, #861 have no
> entry below yet. 2026-12-13 — Fred's answers on #1450, #1457, #3126, #100, #972, PR #3593, size of v0.39.0.
> Labels, milestones and the 18 closures applied on GitHub. `v2` and `future/maybe` comments on hold.
> 2026-12-13 — first draft, for review

# Issue triage: v0.39.0, v2, future/maybe

## Summary

Sort the 130 open issues into v0.38.0, v0.39.0, `v2` and `future/maybe`, close what is done, then tell contributors where help is
welcome. Follows [release-v0380-triage.md](archives/release-v0380-triage.md), which used `future/maybe` to mean v2.

| Bucket | Today | Proposed |
|---|---|---|
| v0.37.0 | 1 | 0 |
| v0.38.0 | 22 | 23 (not reviewed, other colleagues are on it; plus #1921) |
| v0.39.0 | 15 | 20 |
| `v2` | 39 | 47 |
| `future/maybe` | 52 | 22 |
| no bucket (#444) | 1 | 0 |
| to close | | 18, all closed |

## Context

- Rules used:
  - `v2`: the fix needs the new data model (null vs empty, polymorphism, `allOf`, tuples, `$ref` siblings), the new spec parser, or
    OpenAPI 3.x / gRPC. No external contributions.
  - v0.39.0: no change of generated code unless the spec or a flag asks for it, or the code does not compile / is wrong today.
  - `future/maybe`: no commitment. Contributions welcome, after a chat on Discord.
- Method: read the description and last 4 comments of all 108 issues outside v0.38.0. Repros ran with a binary of `release-v038`
  (`a203765c7`), "fixed" ones again on `master` (`e5df1937e`). Issues without a "checked" note below were sorted by reading only.

## Trajectory

1. ✅ Agree on the buckets (this document)
2. ✅ Close, relabel, set milestones. #1921 closes with v0.38.0
3. 📝 Comment on the `v2` issues, then on the `future/maybe` ones (drafts in the appendix)
4. ✅ Milestone cleanup

## Actions

### 1. Decisions for Fred

1. ✅ **#2522, the last issue of v0.37.0**: closed. Works on `master`. `--additional-initialism=VLAN` gives `client/vlans/` and `VLANs`.
   Without the flag: `vla_ns`. Pass the singular only: adding `vlans` gives a `VLANS` field.
2. ✅ **PR #3593**: no action. It targets #484 but implements #1672; Fred has already told the contributor.
3. ✅ **The size of v0.39.0**: not fixed. The list stays in flux until work starts on it, after the New Year.

### 2. Close (18)

- ✅ Closed 2026-12-13: 11, 354, 355, 823, 1425, 1618, 2022, 2376, 2523, 2880.
- ✅ Closed 2026-12-13, with the v0.37.0 tag: 1007, 1736, 1914, 2247, 2522, 2614, 2681, 2785.
- 📝 #1921: open, marked duplicate of #1787, milestone v0.38.0. Close with that release.
- ⛔ Kept open by Fred: #389 (`v2`: revisit for OpenAPI 3 and runtime extensions), #102 (`future/maybe`).

| # | Why |
|---|---|
| 2522 | see above |
| 2247 | ✅ checked: `CurrencySymbolEuro`, `CurrencySymbolDalDotAlef`; builds |
| 2785 | ✅ checked: the default renders `[]string{"foo:bar"}` |
| 1007 | ✅ checked: the error prints the payload as JSON |
| 1736 | ✅ checked on the reporter's spec: `Endpoint1OKBodyDataItems0` and `Endpoint2OKBodyDataItems0` |
| 1914 | ✅ checked, was `v2`: `allOf` plus a polymorphic property round-trips |
| 2681 | ✅ checked, was `v2`: inline array of `Pet` decodes; also builds with `--existing-models` |
| 2614 | ✅ checked on v0.37.0, was `v2`: the int64 bounds compile (#3571). ❌ In a YAML spec, the loader still rejects `9223372036854776000` (`ParseInt: value out of range`): no issue opened yet |
| 1618 | ✅ checked, was `v2`: `multipleOf: 0.01` accepts all 5,000,000 values from 0.00 to 49999.99 (validate v1.0.3 and v1.0.4) |
| 2022 | `--generate-getters` does it (✅ checked) |
| 354, 355, 2523 | duplicates: track in #183 (parent) and #2256 (list of gaps) |
| 1425, 2376, 2880 | duplicates of #1308: `json: cannot unmarshal…` with no location. Still true (checked #2376, #2880) |
| 11, 823 | 2015–2016 ideas, no demand since. #823: the engine is now `go-openapi/codegen`, we won't generate other languages here |

### 3. v0.39.0 (20)

Candidates, not a commitment. Review the list when work starts in January 2027.

#### 3.1 Does not compile, or wrong JSON

| # | From | Finding |
|---|---|---|
| 2956 | future | ✅ 2026-12-23: `c521fc3d6` on release-v039, lifts a child `allOf: [$ref non-object]` (+ x-nullable markers) to the `$ref`; nullable array items stay `[]E` (v2 pointers). Was: ❌ checked: a property `allOf: [$ref: <string enum>]` becomes a struct: rejects `"one-two"`, writes `{"Dashed":""}`. We tell people to wrap `$ref` in `allOf`, and grpc-gateway emits it. Narrow fix: one `$ref` to a non-object = the `$ref` itself. 🔍 If it spreads into the `allOf` code, send it to v2 |
| 1857 | v0.39 | ❌ checked: a property named `validate` does not compile. A rename breaks nobody |
| 2724 | future | ❌ checked: external body type with `noValidation`, the server still calls `body.Validate`. Same family as defect D9 |
| 1879 | v0.39 | ❌ checked: does not compile, unless `hints.noValidation: true` is set, then `map[string]json.RawMessage` works. Doc, or no `Validate` call on `RawMessage` |

#### 3.2 Small, no impact on existing code

| # | From | Finding |
|---|---|---|
| 444 | v0.39 | null transport (dup #279). ⏳ 2026-12-22: `client.InProcessTransport(h)` in runtime, released in runtime v0.36.0 (#595); go-swagger bump `26cde3234` + FAQ `c5f717a96` on release-v039: pipe-based, streams, cancels on body close. Then: close #444/#279 when v0.39.0 ships. Direct typed calls w/o HTTP ⛔ in v1 (server side bound to net/http) → v2 |
| 839 | v0.39 | mostly done (checked): templates get `.Extensions` on operations, parameters, refs, arrays, primitives; missing on object definitions and inline objects. Then close PR #2807 |
| 2249 | v2 | `x-nullable` ignored on response headers (checked). Only specs that set it change, as for #2670 |
| 2292 | v2 | list the values of an enum: additive. A new name per enum, so watch for clashes |
| 1672 | future | constants for integer enums (checked: none today). See PR #3593 |
| 2347 | v0.39 | `flatten --keep-spec-order`: `XOrderLoader` exists since D15 |
| 124 | v0.39 | check for updates: explicit command only, no call home on other commands |
| 2316 | v0.39 | accessors on responders. ✅ 2026-12-22: `Code()` on server responses, committed on release-v039; ⛔ `GetPayload()`, `Headers()` |
| 1098 | v0.39 | name collisions: waits for analysis#276 |

#### 3.3 Larger, or behind a flag

| # | Scope |
|---|---|
| 1450 | a flag maps `type: object` to `map[string]any`. Default unchanged. v2 does it by default and drops the legacy mapping. Picked for v0.39.0 with defect D26 (2026-12-20) ✅ committed 2026-12-22 |
| 1457 | an extra method on responses; `WithPayload` keeps its signature. ✅ 2026-12-22: `WithPayloadValue`, `SetPayloadValue` (server), committed on release-v039 |
| 972 | Go plugin for a custom `strfmt` registry, unix only. See below |
| 732 | custom formats in the generator: same need as #972, design them together |
| 2129 | deepcopy |
| 2998 | body bytes on demand (runtime) |

**#972, narrowed** (Fred, 2026-12-13). Extra languages and extra filters are dropped from the issue. Wasm extensions would cover Windows,
building on the gentesting work, but later.

- Start from `--template-plugin` (`generator/internal/plugins`), which loads a `template.FuncMap` with `plugin.Open`.
- ❌ Checked: plugins do not load in the binaries we release. The same `.so` loads in a cgo build, and fails with
  `plugin: not implemented` in a `CGO_ENABLED=0` build, which `.goreleaser.yaml` and `Dockerfile` use. `--template-plugin` has this
  limit today, and the docs only mention Windows. Users must `go install` with cgo, with the Go version and the dependency
  versions of the plugin.
- 📝 Document this limit for `--template-plugin` now, and give a clear error.
- 🔍 The generator needs the Go type of a format, its package and its zero value. A `strfmt.Registry` alone may not be enough: check
  before fixing the plugin's signature.

### 4. v2 (47)

Moves in:

| # | From | Why |
|---|---|---|
| 1393 | future | nested defaults: needs "unset" vs "zero" |
| 3126 | v0.39 | shared response types. 2026-12-22: flatten step 1 (`expand`) inlines `#/responses/X` into each op, so the generator never sees the shared response; shared types need a leaf package, the code and op stored in the value, new client signatures, cli. v0.39 gets ✅ a FAQ (interface + `errors.As`, payload in `definitions`). Fred retags and drops the milestone |
| 876 | future | tuples, with #1486 and #1591 |
| 1757 | future | unknown subtype: polymorphism redesign (#232) |
| 1276, 1289 | future | tags on an `allOf` member, keywords next to `$ref` |
| 833 | future | client validates parameters: already invariant G5 in [codegen-quirks.md](codegen-quirks.md) |
| 121, 1308, 1234 | future | errors with a location: needs the new parser. #95 (linter) is `v2` and depends on #121 |
| 2999 | future | client response shape: breaking |
| 841, 1485 | future | same family as #10, #98, #99 |
| 100 | v0.39 | needs fakers driven by schemas (#98). Agreed by Fred, 2026-12-13 |

Resulting groups:

- **Null vs empty** (10): 476, 505, 923, 1561, 1601, 1662, 2056, 2166, 1393, 2309
- **Polymorphism** (6): 232, 1570, 2198, 2220, 2413, 1757
- **allOf, additionalProperties** (7): 1880, 1904, 2194, 2269, 2276, 2862, 1276
- **$ref siblings** (3): 2499, 2543, 1289
- **Tuples** (3): 876, 1486, 1591
- **Parser and diagnostics** (4): 95, 121, 1308, 1234
- **OpenAPI 3.x** (2): 1122, 389
- **gRPC, protobuf** (2): 143, 582
- **Test and mock data** (6): 10, 98, 99, 100, 841, 1485
- **Client and server API** (4): 833, 1687, 2760, 2999

Thoughts:

- The first six groups (33 issues), #1122 and #389 depend on `core`. The other 12 depend on those. Suggested order for minor releases: v2.0 = data
  model and parser; then OpenAPI 3.x; then test data and gRPC.
- gRPC: OpenAPI has no field numbers, and protobuf needs stable ones. Generated protos need an extension or a lock file.
  Dynamic messages have the same problem. Settle this before promising anything on #582.
- Duplicates to merge later: #2194 into #1904, #2543 into #2499.

### 5. future/maybe (22)

- **Enums** (5): 484, 861, 868, 1328, 2515. Three kinds of work are mixed here. Additive: #1672 and #2292, moved to v0.39.0.
  Internal: #861 (drop `init()` and `json.Unmarshal`), no API change, safe once output is compared. Breaking: #868 and #1328 (a named type
  for inline enums) and #2515 (no `Dash` in names). No need for one big rewrite: do the first kind, and keep the third for a
  flag or v2.
- **XML** (2): 183, 2256. Planned for v0.40.0 (Fred, 2026-12-29), see [xml-support.md](xml-support.md). Wrapped arrays (#355) do not
  change the Go type; a tagged `XMLName` (#354) does not work with renamed properties.
- **Transports** (5): 9, 144, 150, 178, 962. Websocket and AMQP wait for a runtime/v2. SSE (#150) has the most recent demand
  (2024, 2025). Lambda (#962) and fasthttp (#178) have adapters around `http.Handler`: a doc page may be enough to close them.
- **Other** (10): 102, 865, 869, 917, 1031, 1912, 2077, 2698, 2780, 2854. #2698 and #2854 belong to the parked `generate cli` rethink: warn
  contributors before they start.

### 6. Labels and milestones

1. ✅ `v2`, `future/maybe` and `Candidate v0.39` have a description, and each open issue has only one of them.
2. ✅ New `v2` milestone (47 issues). `Complete functionality`, `Distributed systems ready` and `xp-*` are empty and closed.
3. ✅ #1328 and #1672 moved out of the closed milestone `v0.17`.

## Achievements

- ✅ 2026-12-13: labels and milestones applied to 58 issues, 18 issues closed with a comment. 112 remain open.
- ✅ 2026-12-13: Fred settled #1450, #1457, #3126 and #972 (v0.39.0), and #100 (`v2`). PR #3593 stays as is, v0.39.0 stays open-ended.
- ✅ 2026-12-13: 108 issues read, about 30 checked by running generated code or the CLI.

## Appendix: draft comments

**v2** (47 issues)

> We plan to address this in go-swagger v2. It needs a deep change of the data model and architecture, which the maintainers are
> working on, so we are not accepting external contributions on this issue for now. Use cases and sample specs are still welcome here.

**future/maybe** (22 issues)

> We have no plan or date for this one, but it is open to contributions. Please talk to us on Discord before you start, so we can agree
> on the approach: https://discord.gg/FfnFYaC3k5

No open PR targets a `v2` issue.

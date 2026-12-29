> [!NOTE]
> Last revision: 2026-12-13 — split from [go-swagger-defects.md](../go-swagger-defects.md). Add fixed defects here.

# go-swagger defects: fixed

- ✅ **D24 — `verify server --init-module` writes a `go.mod`**, and fails with `--module-path` (found 2026-12-13, already on master: #3537 +
  #3585). `initModule` skips `VerifyFile` since `f58f65a4e`.
- ✅ **D23 — servers generated with `--flag-strategy pflag` or `flag` ignore their command line** (found 2026-12-13 with #1379). `main`
  calls `NewServer`, which reads the flags, before `flag.Parse()`. `--exclude-spec` is not affected. Fixed in `aace69efe`.
- ✅ **D21 — auto-configured server does not compile with a media type that has no codec** (found 2026-12-12).
  Fixed 2026-12-13 on `release-v038` (`a141ed7a1`): `auto_configure_*.go` has the same stubs as `configure_*.go`, and the
  comment of `CustomConfigure` lists the `RegisterConsumer` / `RegisterProducer` calls to make. A `Codecs` interface was rejected by
  Fred: `CustomConfigure` already does the wiring. Fixture `testdata/bugs/autoconfigure-codec`.
- ✅ **D1 — #2755: int64 limits do not compile.** #3571 (2026-12-08): `15ae84e6e` validators compile (`integerBound`,
   `aboveIntegerRange`, `belowIntegerRange`), `2bcf8a850` comments print bounds in full (`formatNumber`). Fixture
   `testdata/bugs/int64-bounds`.
   Left, upstream: bounds between 2^53 and 2^64 lose precision when go-openapi/spec parses them into `float64`;
   go-openapi/validate's untyped validation compares as `float64`; the YAML loader rejects integers above int64.
- ✅ **D2 — `x-go-type` + `format: date-time` + `hints.noValidation` still validated the format.** #3569:
   `validation/customformat.gotmpl` skips `validate.FormatOf` under `SkipExternalValidation`.
- ✅ **D3 — apiKey `Validate()` named the wrong field.** #3570: `builder.gotmpl` uses `{{ pascalize .ID }}Auth` for every
   scheme.
- ✅ **D4 — Operation name collision on the bitbucket spec** (`.../values` and `.../values/`). Since the naming rework the
   two get distinct names; the same route on both is a server codegen error (e1ceafdfe, release-v038).
- ✅ **D5 — P2: `AddMiddlewareFor` freezes the handler table.** Docs only, decided 2026-12-11: generated `Init` and
   `AddMiddlewareFor` doc comments say "assign every handler first" (31881d7a0).
- ✅ **D6 — Flattened schema `title` changed between runs** (eve-online). Not analysis: the generator mutated the spec
   while building models. The server embeds the flattened spec captured before model generation (595dc994a,
   3013a4827). See [embedded-spec.md](embedded-spec.md).
- ✅ **D10 — `generate support` ignored `--implementation-package`** (bfda672f1, release-v038). `serverOptions` split: new
    `implementationOptions` for `server` and `support`; `--main-package` is a `Server` field. Flags without effect
    removed: `--implementation-package` from `operation`, `--main-package` from `operation` and `support`.
- ✅ **D11 — `-n` help text named flags that do not exist** ("Same as --models"). On master.
- ✅ **D12 — `--with-model-enum-ci` was a no-op in `generate server`** (also client, support, markdown). On master
    (97a780299), `TestEnumCIFlags`.
- ✅ **D13 — Base-import lookup failed on an unusable GOPATH, or with no home directory, despite a valid `go.mod`** (4bd049b56,
    release-v038). `defaultGoBaseImportErr` reads `go.mod` first. GOPATH errors are unchanged for targets outside a
    module (Fred: reorder only). The playground's `GOPATH` workaround is gone; `TestWASI` covers it.
- ✅ **D15 — `--keep-spec-order` broke `--rooted` and relative `$ref`** (temp copy in `/tmp`). x-order added by the spec
    loader (`orderedDoc`, go-yaml transformer `xorder.go`), no temp copy; `WithAutoXOrder` replaced by
    `generator.XOrderLoader` (`b9400181b`, `578bd2d20`, `c79886b85`). Known limit: bare property schemas reached as
    `common.yaml#/name` get no x-order on their sibling properties.
- ✅ **D16 — `--client-package X` did not compile: the facade imported `client/operations`** (found 2026-12-09 checking
    #2949). `clientGenerator.Generate` hard-coded the `client`, `client/operations`, `cli` and `models` paths, so
    `--api-package`, and `generate cli` with `--client-package`, `--cli-package` or `--model-package`, failed too.
    The paths follow the options (815473c3e, release-v038). Test `TestGenerateAndBuildPackageOptions`. Not tried:
    `--existing-models` with a custom client package.
- ✅ **D17 — Two operations on one path with the same operationId: one disappeared** (found 2026-12-11).
    `gatherOperations` renamed only when both method and path differed, so `POST /items` replaced `GET /items`. Now
    the second is named `PostItems`, with a `codegen.operation-renamed` hint (85dedfd1e, release-v038). Only with
    `--skip-validation`.

## Achievements

- ✅ D1–D3 (2026-12-08): no-compile bounds, ignored `noValidation`, wrong apiKey field name. ⭐⭐
- ✅ Parameter order nondeterminism (#3567): `GenParameters.Less` breaks name ties on the location.
- ✅ D11, D12, D15 merged on master; D4, D5, D6, D10, D13, D16, D17 on `release-v038`.
- ✅ Closed during the 2026-12-07 sweep: #2380 (#3565), #2781 (FAQ, #3566), #2044 works, #1086/#2267 closed by Fred.

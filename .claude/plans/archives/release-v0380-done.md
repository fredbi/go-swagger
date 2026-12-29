> [!NOTE]
> **Archived 2026-12-13** — the full plan before the sweep, kept for its commit table and decisions. Open items live in
> [../release-v0380.md](../release-v0380.md). Stale below: steps 1.1–1.5 are done, runtime v0.34.0 is released, no local `replace` is left, and
> #3275 is **not** done (`generate spec` has no flag for it).
> Last revision: 2026-12-13 — server auth B committed, runtime#576 pinned, runtime challenges in review
> 2026-12-11 (evening) — step 8 logging done (codegen diagnostics, 9 commits); defects plan refreshed
> 2026-12-11 — step 6 done (runtime#575 pinned, P2 docs); #1858 done (analysis fix, same-route error); #2309 → v2; #1464 own plan; #1863 done (strfmt.Binary, x-go-file); N1 nested-array enum fixed; checkpoint rewritten
> 2026-12-10 (evening) — #2469, embedded spec, x-go-type builtin done; #1863 in progress
> 2026-12-10 — #477 and #1813 verified fixed; branch is `release-v038`
> 2026-12-09 — playground remote $ref added as a candidate (step 9); triage reviewed; added auth code flow helper, Docker Hub, Hugo markdown, logging rewrite
> 2026-12-09 — triage verdicts done (step 4)
> 2026-12-08 — open questions settled (branch workflow, server auth opt-in, client `auth.go` opt-in);
> added server initialization defects (P1, P2, P3)

# Release v0.38.0

## Summary

v0.38.0 follows v0.37.0, which is nearly closed. Eight work streams:

1. auth: generated server and client code use the new `go-openapi/runtime` auth helpers, with less boilerplate;
   make mTLS easier to set up
2. packaging: deb/rpm for arm64 on CloudSmith (#2446), an apk package, docker images on Docker Hub
3. install docs: fix the CloudSmith badges and links
4. triage the 52 open issues not tagged `future/maybe`; close what we can
5. codegen: replace `generator/renderer.go` file writing with `go-openapi/codegen/genapp`
6. fix the server initialization defects: nil router panics (P1, P3, runtime) and `AddMiddlewareFor` freezing the
   handler table (P2, `builder.gotmpl`)
7. markdown generation: proper anchors (#2612) and Hugo-compatible output (several pages, front matter)
8. logging: rewrite go-swagger logging so codegen collects diagnostics like codescan does, with colorized output

v0.38.0 is the last v0.x release with a broad scope. It clears the issues that would otherwise distract from 2027,
which has one objective: the new spec and analyzer models in go-openapi/core, built to fix the v2 (`future/maybe`)
issues and to support OpenAPI 3.x.

Branch: `release-v038` (worktree `.worktrees/release-v038`), cut from `master` at `2c76222d7`. No PRs: we merge work into the branch directly, then push
and rebase on `master` from time to time so CI runs on it.

## Context

### Upstream dependencies

* `go-openapi/runtime`: last tag `v0.33.6`. Master has 6 unreleased auth commits (PR #570, merged 2026-12-08):
  context-aware `ClientAuthInfoWriterContext`, `client/credentials` (`Cache`, OAuth2 token sources,
  `SessionCookies`), `in: cookie` in client and server `APIKeyAuth`. Its plan
  (`go-openapi/runtime/.claude/plans/client-credentials.md`) sorts the go-swagger auth issues and assesses the
  template work (appendix "go-swagger client generation").
  **We hold the runtime release** until the server auth work (step 1.3) and the P1/P3 fix (step 6) show what else the
  runtime needs (e.g. `WWW-Authenticate` on 401). go-swagger builds against the local runtime checkout (`replace`) meanwhile.
* `go-openapi/codegen`: go-swagger pins `v0.0.10`. `genapp` exists on master (`New`, `Render`, `RenderFile` through
  `os.Root`, `EnclosingModule`, `PackagePath`, `InitModule`, `TidyModule`, `ImportSet`). Local branches
  `feat/genapp-import-set` and `feat/genapp-standalone-init-module` hold more. Needs a tag before go-swagger uses it.

### Packaging today

* nfpm (`.goreleaser.yaml`, `nfpms.linux-distros`) already builds deb and rpm for every linux arch we build
  (amd64, arm, arm64, ppc64le, s390x). No `builds:` filter.
* `release.yml` pushes only `dist/swagger-*.x86_64*.{deb,rpm}` to CloudSmith. So #2446 is mostly a CloudSmith push
  loop plus a check that the arm64 file name and the deb `Architecture` field agree with what CloudSmith expects.
* apk: nfpm supports it, and CloudSmith hosts Alpine repos. apk signing uses an RSA key (not GPG), so it needs its own
  key and secret. See [feedback on nfpm GPG keys] in memory: DSA and subkeys fail for nfpm.

### Install docs

* `docs/doc-site/install/install-distro.md` uses `api-prd.cloudsmith.io/v1/badges/...` badges (broken) and
  `cloudsmith.io/~go-swagger/...` package-detail links that land on unfriendly pages. `README.md` has the same.
  Both files have uncommitted edits on `master` right now: check what they are before touching them.

### Issue triage

52 open issues have no `future/maybe` label (91 have it). First-pass sorting by title and labels, not yet checked
against `master`: [release-v0380-triage.md](release-v0380-triage.md).

### Server initialization defects

Listed in [go-swagger-defects.md](../go-swagger-defects.md) D5 (P2); full diagnostic in go-openapi/runtime
`.claude/plans/references/router-panics.md`.

* P1, P3 (runtime): `NewContext` and friends keep a nil `routes`; only `NewRouter`, called from `RoutesHandler`,
  replaces it. `LookupRoute` and `AllowedMethods` dereference the nil router: `api.Init()` + `HandlerFor` + a request,
  or an untyped `ctx.RouteInfo(req)`, panic. `NewRouter` also writes `ctx.router` without locking (race on two
  concurrent `RoutesHandler` calls). Proposed fix: `Context.getRouter()` under a `sync.Once`.
* P2 (go-swagger): `initHandlerCache` (`builder.gotmpl:456`) copies `o.XxxHandler` by value; `AddMiddlewareFor`
  calls `Init()`, so a handler assigned after it never runs (501 from the stub). Options: (a) late binding with a
  closure per signature variant, (b) docs only. Decided 2026-12-11: (b).

### Renderer

`generator/renderer.go` (325 lines) resolves the target folder from `TemplateOpts`, renders, formats and writes with
`os.WriteFile`. File names come from the spec. `genapp.RenderFile` writes through `os.Root` and rejects `..` and
absolute targets, which also closes a path-traversal surface from untrusted specs (see the codegen injection sweep).
`generator/internal/language/golang.go` has its own module/GOPATH detection (the `target must reside inside...`
error from #1813); `genapp.PackagePath` / `EnclosingModule` can replace it. `--parallel` (#3568) renders
concurrently, so `GoGenApp` must be safe to share or one per worker.

## Trajectory

1. Auth [local runtime via `replace`; runtime release after]
   > Generated code wires the runtime helpers; users configure auth with options, not by editing generated stubs.

   1. 📝 Client: bump runtime, docs pointing to the runtime client-auth page. No template change.
      Closes the client half of #2891, #3111 (and #2175, #2521, #2243 which are already `future/maybe` or closed).
   2. 🔍 Client, opt-in: generated `client/auth.go` from `securityDefinitions` (scheme constants, per-scheme helpers
      over `credentials.*`, `ClientCredentials` for OAuth2 `application`); CLI template gets
      `--client-id` / `--client-secret`. Needs a generation option name and a minimum-runtime gate.
   3. ⏳ Design settled: [server-auth.md](server-auth.md) (2026-12-11). Context variants coded (2026-12-12). Next: runtime R2.
      Server: `builder.gotmpl` exposes the `*Ctx` authenticators (#2070). Default output keeps today's
      `NotImplemented` stubs. A new opt-in generation option wires runtime server auth helpers instead.
      Those helpers do not exist yet: we write them in runtime as the templates need them, and decide the option's
      shape by doing it on a real spec.
   4. 🔍 Server: `WWW-Authenticate` on 401 (#2647) — likely the first runtime addition found by step 1.3.
   5. 🔍 mTLS: generated server already has `--tls-ca`. Look at what is still painful: TLS key password (#1379, design in [tls-key-passphrase.md](tls-key-passphrase.md)),
      client-cert identity as a principal, per-operation mTLS (#2877 — runtime plan put it out of scope; likely
      document a middleware recipe, then close or park).
   6. 🔍 OAuth2 authorization code flow helper fed with the spec's `authorizationUrl`, `tokenUrl` and scopes, for
      client and server. Client side stays an example for now (runtime `docs/examples/client/authcode`).
      * Server side (Fred, 2026-12-13): an example, not a helper. Refresh `go-swagger/examples/oauth2`, after v0.38.0: see
        "Next release" below.

2. Packaging [🛠️]
   1. ✅ #2446: x86_64 + arm64 deb/rpm pushed to CloudSmith, one file per `cloudsmith push` call (1a0b9d954).
      armv6/ppc64le/s390x stay on the GitHub release only.
   2. ✅ apk: nfpm `apk` format, x86_64 + arm64 pushed to CloudSmith `alpine/any-version` (3a7136977). Packages are
      unsigned: CloudSmith signs the APKINDEX (key `EB8028EFE35B32AD`), apk trusts packages through it (tested in
      `alpine:3`). First real `cloudsmith push alpine` not yet seen (file name `swagger-*.apk` vs `go-swagger-*.apk`).
      * ✅ apk signing (ec92c5eac): the PEM key is extracted in CI from `GPG_NFPM_KEY` with gpgsm (self-signed cert
        on the keygrip, `--export-secret-key-raw`), re-protected with the GPG passphrase; `key_name: go-swagger`;
        `go-swagger.rsa.pub` attached to the release. apk, deb, rpm share one RSA key.
      * ✅ `signs` fixed (54c767ba4): the `.sig` files signed `GPG_PASSPHRASE` (fed on stdin, no `${artifact}`), not
        the files. Checked on v0.36.8 `go-swagger-checksums.txt.sig` (hash prefix `4447` vs file `ceed`).
      * Release preparation: signatures [⏸️ no action until Fred says so]. Faulty `signs` block since
        `d2dcbb439` (#3296, 2026-03-15): 16 releases v0.33.2–v0.36.8, 28–30 `.sig` each (~470 files, ~5.3k
        downloads). Each `.sig` signs the passphrase with the DSA asset key `E9627BC5…32475DCD`: an offline oracle
        for passphrase guesses (strength decides the risk), and no `.sig` ever verified its file.
        1. 🚨 Rotate the GPG passphrase: both keys (asset DSA key, `GPG_NFPM_KEY`) and `CI_BOT_GPG_PASSPHRASE`
           together. Can happen before the release. Fred, in the bot settings.
        2. 📝 After rotation: delete the old `.sig` assets from the 16 releases (`gh release delete-asset`). Public
           action: ask before running.
        3. ❌ Re-sign old releases: ~470 files via a one-off workflow, and nothing trusted ties today's files to the
           published ones (`go-swagger-checksums.txt` was never validly signed either). Users move to v0.38.0.
        4. 📝 v0.38.0 release notes: signatures on v0.33.2–v0.36.8 never covered their files and were removed;
           v0.38.0 is the first release with valid signatures. Fix-and-rotate, no CVE.
        5. 🔍 Optional, with the rotation: move the asset key from DSA (deprecated in OpenPGP) to RSA or Ed25519.
           Users then need the new public key.
      * ⏸️ Alpine aports `testing`: visibility, but maintenance burden. Later.
   3. ✅ Release dry-run (goreleaser snapshot): every linux arch gets deb/rpm/apk; deb `arm64`, rpm `aarch64`, apk
      `aarch64` checked inside the packages
   4. 🔍 Docker Hub: what it takes to publish our images there too (account/org, token secret, `build-docker.yaml`
      push target, rate limits, README sync)

3. Install docs [📚]
   1. ✅ CloudSmith badges updated (Fred). Badge links restored (82ea45793): the relearn lightbox wrapped each linked
      image in a second link; `imageEffects.lightbox: false` in the front matter of the 5 pages with linked badges
   2. ✅ Links to Cloudsmith's setup page and its `#formats-deb` / `#formats-rpm` / `#formats-alpine` sections
      (82ea45793). 🔍 Check `#formats-alpine` exists after the first apk push
   3. ✅ arm64 and apk instructions in `install-distro.md` (Alpine install/uninstall tabs, `alpine.png` icon)

4. Issue triage — ✅ verdicts reviewed 2026-12-09, see [release-v0380-triage.md](release-v0380-triage.md)
   1. ✅ Fix the crash / no-compile defects
      * ✅ #1858 (`GET /a` + `POST /a/` panicked at startup). Cause: runtime `DefaultRouter` cleans spec paths
        (`fpath.Join`), then `ParamsFor("POST", "/a")` hit a nil operation in `SafeParamsFor`. No runtime change for
        v0.38.0 (Fred, 2026-12-11)
        * analysis#273 (`SafeParamsFor` returns no params for a missing operation), pinned 197fd8e2e (`* closes #1858`)
        * fixture `trailing_slash_1858`: `GET` and `POST` served with or without the slash (b8a9fbd7e)
        * same method on `/a` and `/a/` is a codegen error for server and support (e1ceafdfe); bitbucket canary is a
          `knownServerFailure` (DELETE, GET on `.../values` and `.../values/`)
        * ⛔ full support of distinct `/a` and `/a/` (exact match, then slash-toggled fallback in the runtime router;
          handler keys by spec path): v2 design. denco already routes them apart; the client keeps the slash
      * ✅ #1863 (binary param, client): see 4.6
      * ✅ N1 (enum in an array of arrays, follow-up of #1942): `ItemsEnum` + new `GenSchema.ItemsEnumSchema` carried
        through nested arrays, so the model template defines `validate<Prop>ItemsEnum` with the innermost type
        (a12315a9f, fixture `nested_array_enum`). Simple schemas were never affected: server parameters validate
        nested enums inline at every depth; pinned by fixture `nested_array_enum_params` (7b3c32db2). Neither side
        validates response header enums, and the client validates no request parameter (v2)
   2. ⏳ Close-after-work: #477 (test + doc fix) waits for the merge of `release-v038`; #1813 and #1361 closed
      * ✅ #1361: closed on GitHub by Fred (2026-12-11), no further work
      * ✅ #1813 reproduced on 2026-12-10 without `--init-module`; with it, plus `go mod tidy`, the server builds.
        The GOPATH error now suggests `--init-module` or `go mod init`. Closed on GitHub by Fred (2026-12-11).
      * ✅ #477: runtime v0.33.6 already moves the spec with `middleware.WithUISpecURL` in `api.Middleware`.
        `configure_{name}.go` now holds this as a comment; docgen docs fixed; `TestServerRuntimeSpecPath` in
        `hack/server_runtime_nonreg_test.go` covers it. Committed (de80ff908); close on GitHub after the merge of
        `release-v038` into `master`.
      * ✅ #2132: `swagger serve --watch` committed 2026-12-10 (d1cb2b12e) (recording loader injected in `loads.Spec` and
        `analysis.Flatten`, directory watch, 200 ms debounce, keeps the last good spec)
      * ✅ #2797: `swagger completion [bash|zsh|fish|powershell]` prints cobra-rendered scripts (embedded; rendered
        by `hack/completion-scripts`, its own module, so no cobra dep in swagger); hidden `__complete` answers them
        from go-flags; `complete -C` kept. Tested in real bash (with bash-completion) and zsh. Committed 169a756c7.
        Packaging (step 2): goreleaser hook `swagger completion bash|zsh` → nfpm contents.
      * ✅ `hack/server_runtime_nonreg_test.go` runs in CI: job `server-runtime-test` in `integration-test.yml`
        (ubuntu, oldstable + stable), gated by `integration-test-complete`. Committed b9808478d.
      * ✅ #2635: an `any` value in a required map is checked `== nil` instead of `validate.Required`, so "", 0, false
        pass. Behaviour test `required_map_values_2635` in `TestGenerateAndTest`. Committed 1cd09a531.
        Left as is (v2 pointer/nullable rethink): `null` map values are rejected only under an inline, required
        container; `x-nullable: true` on the values has no effect; a named map type never rejects `null`.
   3. ✅ Short list settled (2026-12-11)
      * ⛔ #2309 (`Validate` on server params): deferred to v2. A required parameter is checked on the raw request
        and is not a pointer, so a params struct can't validate itself; a partial `Validate` would differ from model
        `Validate` and break again in v2. v2 acceptance criteria G5, G6 in [codegen-quirks.md](../codegen-quirks.md).
        ✅ #2309 labelled `future/maybe`, PR #2387 closed, both with comments (Fred, 2026-12-11)
      * 📝 #1464 (duplicate YAML keys): ⏳ upstream work under way in parallel (2026-12-11); own plan, [yaml-duplicate-keys.md](yaml-duplicate-keys.md) — move the
        go-openapi loader to `go-openapi/go-yaml` (testify, swag), then a go-swagger opt-in flag. Later this month
      * ⏸️ #3526 ("would regeneration change generated files"): followed up by the contributor in PR #3537 (initial
        `verify` command). Release it when the PR is ready, tentatively v0.37.0. The PR covers only the start:
        📝 once it merges, open enhancement issues for the rest of the story
      * ✅ #3275: fixed in `go-openapi/codescan`; go.mod pins codescan master (9ac19ca1a) until it is released
      * ✅ #1787 (2026-12-10): the spec declares `produces: [text/plain]` for JSON responses, so the client picks
        `TextConsumer`. Runtime branch `fix/text-consumer-error`: `TextConsumer` error names the target type and the
        fix; the client wraps consume errors with media type and status (not reader errors: typed responses stay
        type-assertable; `io.EOF` unchanged). go-swagger: generation warning when every produced media type is
        text-only and a response schema is an object, array or map (91 of 162 operations on the issue's spec); FAQ
        entry updated. go-swagger 84955d30b + d16f4f358, and 7a7595c49 for body parameters vs `consumes`. Decided: no lenient decoding in the runtime consumers (a wrong media type does not round-trip); runtime merged as #573;
        go.mod pins runtime master (a270cb386).
   4. Still to check
      * ✅ #2469 (e65b8d95c): regression test, CI green on Linux, macOS and Windows: validate, flatten and
        flatten --with-expand all reject a `$ref` to a missing file and accept the corrected spec. Not reproducible on
        master; the reported mismatch was fixed long ago. On Windows the resolver lower-cases the opened path.
      * ✅ #2670 (empty query/formData values, f37290e95), option A decided 2026-12-10: an optional `allowEmptyValue`
        parameter becomes a pointer (`operation.go`, `IsNullable = !param.Required`); the server binds `?name=` to
        `""` for strings (replaces the default), other types stay unset; the client leaves out `nil`, sends `""`.
        Behaviour fixtures `empty_param_values_2670` (server and client) in `TestGenerateAndTest`. Docs: "Parameters"
        in `models/nullability.md`.
        * ⚠️ Breaking for specs with `allowEmptyValue` on an optional parameter: `T` → `*T` in server and client
          params. 📝 Say so in the v0.38.0 release notes.
        * ✅ Runtime untyped binder: same rule, plus a fix for the validate panic on a nil `*T` struct field.
          Runtime merged as #572; go.mod pins runtime master (a270cb386).
   5. ✅ Embedded spec (595dc994a, 3013a4827): one flattened spec, captured before model generation, written to
      `restapi/swagger.json` and embedded into `SwaggerJSON []byte`; `--exclude-spec` flattens at startup
      (`LoadFlatSpec`). Fixes the eve-online nondeterminism (defect D6). See [embedded-spec.md](embedded-spec.md)
      * ⚠️ Breaking. 📝 Release notes: `FlatSwaggerJSON` removed (generated code and `GenApp`);
        `loads.Embedded(SwaggerJSON, FlatSwaggerJSON)` → `loads.Analyzed(SwaggerJSON, "")`; `SwaggerJSON` is `[]byte`
        and holds the flattened spec, so the served `/swagger.json` changes; custom layouts listing `embedded_spec`
        must add the `swagger_json` entry.
      * 📝 Regenerate examples on the full branch before release.
   6. ✅ #1863: `format: binary` outside a body or response did not compile or rejected every value. See
      [binary-format.md](binary-format.md)
      * `strfmt.Binary` (strfmt#337, with `Bytes`, `PathEscape`/`QueryEscape`, `UnescapePath`/`UnescapeQuery`),
        pinned 6ea39a4ca (`* closes #1863`)
      * `x-go-type` with a builtin type and no `import` (fa8d9410c)
      * resolver: `strfmt.Binary` everywhere, a stream only at the top of a body or response, inline or `$ref`
        (64792ff81); harness modules use go-swagger's go-openapi versions (5d535247d)
      * `x-go-file: true` turns a formData string into a file, for specs converted from OpenAPI 3 (0ab9a70e9)
      * ⚠️ Breaking. 📝 Release notes: model properties, items and definitions with `format: binary` go from
        `io.ReadCloser` to `strfmt.Binary`; opt-outs: a builtin `x-go-type` (value body), `x-go-file` (uploads)
   7. ⛔ Posting comments, closing (12), relabelling `future/maybe` (20), opening new issues — on hold until you say so

5. Codegen: renderer on `genapp` [🧪]
   > Purpose of this early migration (Fred, 2026-12-11): find the quirks and gaps of `genapp` from real usage. When go-swagger
   > needs something `genapp` lacks, evolve `genapp`; do not work around it here. Keep `go.mod` ahead of GOPATH (4bd049b56).

   1. 🔍 Map `renderer.write` / `location` / `format` onto `genapp.New` + `RenderFile`; list what genapp lacks
      (`SkipExists`, `literalPaths`, per-template `SkipFormat`, log lines, file modes)
   2. 📝 Wire against the local codegen checkout (`replace`); tag `go-openapi/codegen` once `genapp` settles, then bump
   3. 📝 Switch the renderer; replace `language.golang` module detection with `genapp.PackagePath`
   4. 📝 Regen-diff vs a baseline binary over `hack/codegen-testdata.yaml` and the examples (must be zero diff)
   5. 🔍 Follow-ups: `ImportSet` for #3526 ("would regeneration change files"), `TidyModule` behind an option

6. Server initialization defects
   1. ✅ Runtime P1/P3: `Context.getRouter()` builds the `DefaultRouter` under a `sync.Once`; `LookupRoute`,
      `AllowedMethods` and `NewRouter` go through it. Merged as runtime#575 (b953530); go-swagger pins it (93ab85e59,
      squash at release); fixture `handler_for` (03baa9bc8). Ships in the held runtime release. Tests: fresh untyped and routable contexts, a
      router passed in is kept, `-race` with concurrent first use. Checked: the race shows on master
      (`router.go:63`); P1 on a generated server panics with v0.33.6, 200 with the fix
   2. ✅ P2: (b) docs only (Fred, 2026-12-11: no late binding, the API scaffolding is complex enough). The middleware
      page already had it; generated `Init` and `AddMiddlewareFor` doc comments now say "assign every handler first"
      (31881d7a0)
   3. ✅ D5 closed in `go-swagger-defects.md`

7. Markdown generation [📚]
   1. ✅ Anchors declared the proper way; heading slugs match links (#2612, 9765eff81). 📝 Release notes. Decided 2026-12-10:
      `--markdown-anchors=github|attributes`, default `github`, `<span>` output dropped. See [markdown-anchors.md](markdown-anchors.md)
   2. 🔍 Hugo-compatible doc generation: several pages, front matter, maybe shortcodes

8. Logging
   > Inputs gathered in memory `project_logging_redesign`: 41 `log.Print*` calls on the std logger, no per-run
   > logger; `DumpData` and test capture locks; the playground gets codegen errors as one flat string.

   1. ✅ Codegen diagnostics, see [codegen-diagnostics.md](codegen-diagnostics.md): shared cmd logger (`-q`,
      `--colorized`, `--min-severity`), `GenOpts.OnDiagnostic` down to the resolvers, no `log` in `generator/`, coded
      warnings and rename hints, a summary with counts, the stopping error as a `cmd.failed` diagnostic
      (46a66c590 … 85dedfd1e). 📝 Release notes: log lines replaced by diagnostics; `DEBUG` for `generate spec` hints
      replaced by `--min-severity=hint`
   2. ✅ Playground shows codegen diagnostics with code and location (7bdd8023a). 🔍 Not checked in a browser
   3. ♥️ Other commands (validate, diff, flatten…) and more decision hints: after v0.38.0 unless time allows

9. ♥️ Playground: remote `$ref` and spec actions — **candidate only, if time allows** (Fred, 2026-12-08)
   > A fetch-backed `http.Client` in the wasi build, so remote `$ref`s load through the browser; then flatten,
   > expand and mixin demos. Design in `codegen-playground.md`, Trajectory 6. Otherwise after v0.38.0.

10. Release prep
   1. 📝 Tag `go-openapi/runtime`, `go-openapi/codegen`, `go-openapi/strfmt`, `go-openapi/analysis` (and codescan); drop the `replace`
      lines; bump to the tags
   2. 📝 Migration notes on the doc site (auth option, minimum runtime version)
   3. 📝 Release notes review
   4. 📝 After `release-v038` merges into `master`: close #477 on GitHub (fixed by de80ff908 and the docgen docs)

## Checkpoint 2026-12-11

`release-v038` at `f58f65a4e` (rebased on master `0a9fe66c1` on 2026-12-13, old history on `backup/release-v038-before-rebase`), nothing pushed. Commits since `master` (`2c76222d7`), oldest first:

| Commit | What |
|---|---|
| de80ff908 | configure file shows how to serve `swagger.json` under the base path (#477) |
| 9d7054ddf | GOPATH error suggests `--init-module` (#1813) |
| d1cb2b12e | `swagger serve --watch` (#2132) |
| 169a756c7 | `swagger completion` (#2797) |
| b9808478d | CI runs `hack/server_runtime_nonreg_test.go` |
| 1cd09a531 | required map of `any` accepts "", 0, false (#2635) |
| 1a0b9d954, 3a7136977, ec92c5eac, 54c767ba4 | arm64 deb/rpm, apk packages and signing, `signs` fix (#2446) |
| 82ea45793 | install docs: badge links, CloudSmith setup pages |
| f37290e95 | optional `allowEmptyValue` parameters are pointers (#2670) |
| 84955d30b, d16f4f358, 7a7595c49 | warnings when `produces` / `consumes` cannot decode a schema, FAQ (#1787) |
| a270cb386, 9ac19ca1a, 6ea39a4ca | go.mod: runtime, codescan, strfmt pseudo-versions (squash at release, action 12) |
| 9765eff81 | `--markdown-anchors` (#2612) |
| e65b8d95c | #2469 regression test |
| 595dc994a, 3013a4827 | embedded spec: flattened, captured before models, `swagger.json` + `//go:embed`, `LoadFlatSpec` |
| fa8d9410c, 5d535247d, 64792ff81, 0ab9a70e9 | #1863: builtin `x-go-type`, harness versions, `strfmt.Binary` resolver, `x-go-file` |
| a12315a9f, 7b3c32db2 | N1: nested-array enum helper; nested enum parameters fixture |
| e1ceafdfe, 197fd8e2e, b8a9fbd7e | #1858: same-route codegen error; analysis pseudo-version (squash at release); fixture |
| 31881d7a0 | P2: generated `Init` and `AddMiddlewareFor` doc comments (assign handlers first) |
| 93ab85e59, 03baa9bc8 | runtime pseudo-version b953530 with P1/P3 (squash at release); `handler_for` fixture |
| 46a66c590, c3caea0d5, 2863b5b67, 0a4c02f6b, 7bdd8023a | codegen diagnostics: `diag` logger, `GenOpts.OnDiagnostic`, no `log` in generator, `--min-severity`, playground |
| 04a2640b5, 0f00005f0, 1af3bdbbf | summary counts, rename hints, `cmd.failed` error diagnostic |
| 85dedfd1e | `gatherOperations` kept only one of two operations on a path sharing an operationId |
| 815473c3e | client and cli imports follow `--client-package`, `--api-package`, `--cli-package`, `--model-package` (defect D16) |
| bfda672f1 | `generate support` applies `--implementation-package`; flags without effect removed (defect D10) |
| 4bd049b56 | import path: `go.mod` read before GOPATH; playground workaround removed (defect D13) |
| ec6947cdd | lint: `typeKindPrimitive`, complexity thresholds at 35, unused `nolint` removed |
| 4926c17d9 | server auth: `…AuthCtx` fields, commented examples in `configure_*.go` (#2070) |
| f8c5845e3 | `--with-auth-context`: context-aware auth stubs and `Authable` |
| 5adea8b1d | runtime bump to 49a5cb8 (nil context, runtime#576) |
| 24ca7242f | runtime bump to 4dfaa36 (`WWW-Authenticate` challenges, runtime#577) |
| 22fe0c98f | runtime bump to 2f25492 (auth helpers, runtime#578) |
| ae69e6fd5 | `generate markdown`: sorted oauth2 scopes |
| a203765c7 | `--with-auth`: generated `auth_{name}.go` |
| 6d8fa32b4 | `--with-auth-request`: auth functions that get the request |
| a141ed7a1 | D21: `auto_configure` compiles for media types without a codec |
| 6d31a9842 | runtime pinned to 2bc5fd1 (#579) |
| b693bca6a | `generate client --with-auth` |
| 72f2265b5, 06f31cd33, 9473331f7, 21d500cbf | YAML keys, valid YAML output, YAML flags, playground flags (other session) |
| 58ce2422f | runtime bump to a403711 (runtime#580) |
| 28e7b3e96 | `x-go-cookie` (#3111), FAQ OAuth2 refresh (#2891) |
| 5d29161c5 | validate: unused subtypes warning (other session) |
| 8033302df | runtime bump to 067ebf9 (runtime#581, #582) |
| f9f21cf19 | `x-go-client-cert` (#2877) |
| aace69efe | `pflag` and `flag` servers read their flags (D23) |
| 4bf23264d | runtime bump to 8b4ba85 (runtime#583) |
| 84705904b | `--tls-key-passphrase-file` (#1379) |
| 1283464c7 | runtime bump to v0.34.0 |
| f58f65a4e | `verify server` ignores `--init-module` (D24) |

**Resume here (2026-12-13)**: server auth, [server-auth.md](server-auth.md): done (`6d8fa32b4`, runtime pinned `22fe0c98f`). D21 fixed (`a141ed7a1`). Next: client
`auth.go` (1.2), `genapp` (5), Hugo docgen (7.2), Docker Hub (2.4). #1464 runs in parallel. Steps 4 and 6 code items done. #2309 deferred to v2. #1464 has its own plan, later this month.

Housekeeping, any time:

* ✅ Merged runtime worktrees and local branches deleted (12, 2026-12-13). Left: `exp/plans`, `chore/prepare-v1`, `fix/375-router-context`
* Delete merged branches and worktrees: `fix/2469-windows-refs` + `.worktrees/fix-2469`; strfmt `feat/binary-format` + `strfmt/.worktrees/binary` (merged as strfmt#337); analysis `fix/safe-params-missing-operation` + `analysis/.worktrees/safe-params` (merged as analysis#273); the 2019 `fix-1863` branch (superseded).
* Regenerate the examples on the full branch before release (embedded spec and `strfmt.Binary` change them).
* Release notes to write (breaking): `T`→`*T` for optional `allowEmptyValue` params; markdown anchors; embedded
  spec (`FlatSwaggerJSON` removed, `SwaggerJSON []byte`, custom layouts need `swagger_json`); `format: binary` in
  models is `strfmt.Binary`; new: `x-go-file`, builtin `x-go-type`. Not breaking but visible: codegen output is now
  diagnostics (`--min-severity`, codes, one summary), `generate spec` `DEBUG` → `--min-severity=hint`.
  Removed flags, which had no effect (now `unknown flag`): `--implementation-package` from `generate operation`,
  `--main-package` from `generate operation` and `generate support`.

## Actions

Ordered by priority.

1. ✅ Crash / no-compile defects (step 4.1): #1858, #1863, N1
2. ✅ CloudSmith arm64 push + doc fixes (steps 2.1, 3.1–3.3)
3. ✅ Runtime P1/P3 fix (step 6.1): runtime#575, pinned 93ab85e59
4. ✅ P2 docs (step 6.2)
5. 🔍 Server auth option by prototype (step 1.3): generate a server from a spec with basic, apiKey (header, query)
   and oauth2 schemes; write the runtime helpers it needs; list runtime additions (`WWW-Authenticate`, ...)
6. ✅ Client `--with-auth` (`b693bca6a`), [client-auth.md](client-auth.md). Example `prewired-auth`: parked in go-swagger/examples as `a50dc6d` on the local branch `prewired-auth` (unpushed). After v0.38.0: bump `go.mod` to the released runtime, regenerate, merge
   * ⏳ Next (Fred, 2026-12-13): finish all the auth issues before `genapp`. #3111: design in [cookie-auth.md](cookie-auth.md), which also
     lists what is left on #2891. Done. #2877: design in [client-cert-auth.md](client-cert-auth.md), runtime part goes in before its release
7. 📝 Release `go-openapi/validate` and `go-openapi/runtime` (Fred, 2026-12-13: a bit later). Runtime once steps 1.3 and 6.1 have settled what it needs
   * ✅ runtime v0.34.0 released 2026-12-13, with `StaticKeys` aligned (runtime#584). `validate` v1.0.5 in go.mod
   * 📝 Runtime release notes: 401 when a required scheme has no authenticator (#581), `WWW-Authenticate` challenges (#577), empty
     `allowEmptyValue` parameter bound as `""` (#572)
   * ✅ go-swagger go.mod on runtime and server-middleware v0.34.0 (`1283464c7`). 📝 Left: examples branch `prewired-auth`; `codescan` still a pseudo-version, tag it
8. 🔍 Renderer gap list against `genapp` (step 5.1) — before tagging codegen
9. 🔍 mTLS: write down what users struggle with today (issues, discussions) before deciding (step 1.5)
10. ✅ apk feasibility (step 2.2): done, see step 2.2
11. ⏸️ Signature cleanup before tagging (step 2.2, "Release preparation: signatures"): rotate the passphrase,
    delete the old `.sig` assets, write the release-notes paragraph. On hold until Fred says so.
12. ⏸️ Before tagging: squash every commit that touches go-swagger's `go.mod` (today the runtime bump a270cb386,
    the codescan bump 9ac19ca1a, the strfmt bump 6ea39a4ca, the analysis bump 197fd8e2e and the runtime bump
    93ab85e59, plus any later ones) into one commit that pins the released tags. Keep all their
    `* closes #N` lines (#2670, #1787, #1863, #1858, #3275, …) in the squashed message

## Next release (after v0.38.0)

Decided by Fred on 2026-12-13. Not in v0.38.0.

1. 📝 Runtime: more ready-made checkers for `--with-auth`, next to `StaticKeys` (design notes: last appendix of [server-auth.md](server-auth.md))
   1. 📝 Token introspection (RFC 7662), in `runtime/security`, standard library only
   2. 📝 JWT check with the issuer's public keys, in a separate runtime module (JWT library)
2. 📝 Login flow (redirect, callback, code exchange): an example, no runtime code. Refresh `go-swagger/examples/oauth2` [📚]
   * Generate it with `--with-auth`, and use the JWT or introspection checker once it exists
   * ❌ `implementation.go` uses one fixed `state` for all logins: make it random, one per login
   * ❌ it logs the authorization code and the raw token: remove
   * ❌ it accepts any token that Google's userinfo endpoint accepts, also one issued to another application: check the audience
   * Update the runtime page that mirrors it, `docs/doc-site/usage/examples/auth/oauth2-access-code.md`

## Achievements

* Triage (step 4): #477, #1813, #2132, #2797, #2635, #3275, #1787, #2469, #2670, #1863, N1 fixed or covered; embedded
  spec reworked (one flattened spec)
* Packaging and install docs (steps 2, 3): arm64 and apk on CloudSmith, valid release signatures
* Markdown anchors (step 7.1)
* Codegen diagnostics (step 8) ⭐⭐

## Appendix: open questions

* ❌ The renderer switch changes how files are written (rename via `os.Root`, symlink handling). Users who generate
  into a symlinked folder may see a change. Needs a release note.
* ❌ A local `replace` breaks CI on `release-v038`. Before each push, swap the `replace` lines for pseudo-versions
  of runtime and codegen commits already pushed upstream; restore the `replace` lines afterwards. Do not push a
  `go.mod` with a local `replace`.

### Settled (2026-12-08)

* ✅ Branch workflow: no PRs; merge into `release-v038`, push and rebase on `master` from time to time for CI.
* ✅ Server auth: existing stubs stay the default; an opt-in option uses new runtime server helpers.
* ✅ Client `auth.go`: opt-in.
* ✅ Local dev: `replace` directives to the local `go-openapi/runtime` and `go-openapi/codegen` checkouts, since both
  will move while we wire them in. Tags for both come before the go-swagger release.

[feedback on nfpm GPG keys]: ../../../../../.claude/projects/-home-fred-src-github-com-go-swagger-go-swagger/memory/feedback_goreleaser_gpg.md

> [!NOTE]
> Last revision: 2026-12-07 (closed; parked CODE items moved to `../go-swagger-defects.md` and the runtime plan)

# Doc issues: answer the open `doc` issues on the doc site

## Summary

149 open issues carry the `doc` label (`doc-issues.txt`). We answer each one either with a page section or with a FAQ
entry built the old way: the user's question, the maintainer's answer, "Originally from issue #N". Answers get checked
against current code before they go in: about 20 maintainer answers in the threads are stale.

Triage (4 agents, one row per issue, full table in [doc-issues-triage.md](doc-issues-triage.md)):

| Verdict | Count | Work |
|---|---:|---|
| FAQ | 62 | a FAQ entry |
| FAQ+PAGE | 14 | a FAQ entry pointing at a page section |
| PAGE | 5 | a page section |
| RUNTIME | 17 | answer belongs to the go-openapi/runtime doc site; FAQ entry links there |
| CODE | 7 | needs a code change: park |
| CLOSE | 44 | already covered by the new site (≈20), obsolete, off-topic, or OpenAPI 3: close with a link |

## Context

- Worktree `.worktrees/doc-issues`, branch `doc-issues`, from `master` at the #3553 merge.
- Thread dumps (all comments, maintainers tagged): `/home/fred/tmp/claude-1000/s/313121241432/scratchpad/issues/txt/`.
  The scratchpad can be cleared; `gh issue view N --comments` refetches.
- Previous round: [doc-site-use-cases.md](doc-site-use-cases.md). Its Appendix C mapped the old FAQ; this plan extends
  the FAQ, it does not re-map it.
- FAQ entry format (existing files): `### <question>`, `_Use-Case_:` quoting the user, `**Answer**:`, then
  `Originally from issue [#N](...)`. Keep it. Rewrite the answer when the maintainer's is stale, and link to the page
  section when one exists.

## Trajectory

1. ✅ Settle the open questions (Appendix A)
2. 📝 Page work [📚]
   > Cross-cutting gaps that several issues hit. Write these first: FAQ entries then link to them.
   1. 📝 `client.md`: handle error responses (type switch on `*XxxDefault`, `*XxxNotFound`, `runtime.APIError`);
      authentication moved out of the XML section; file upload and download
   2. 📝 Server auth: one section (or `server/auth.md`) for `BasicAuthenticator`, `APIKeyAuthenticator`,
      `BearerAuthenticator`, `APIAuthorizer`, the principal, request access. Fix the `setupMiddlewares` bug below
   3. 📝 `middleware.md`: response logging, request context values, extra routes outside the spec
   4. ⏳ `server-configuration.md`: written (files you own, hooks, handler wiring, dependencies, flags, errors). Review
   5. 📝 Media types: how server and client pick a consumer or producer, registering one (`ByteStreamConsumer`,
      CSV, `*/*`), per-response media types, file responses
   6. 📝 Install: fix the docker alias outside `$HOME` (#1288), add an uninstall section (#2636)
   7. 📝 `requirements.md` / `faq_setup.md`: "undefined: strfmt" and missing `go-openapi/*` modules after generation
3. 📝 FAQ entries [📚]
   > One file at a time. I write the first file by hand to set the pattern; you review; subagents do the rest.
   1. ✅ `faq/codegen/faq_server.md`: 19 new entries + old ones fixed (pilot)
   2. ⏳ `faq/codegen/faq_model.md`: 17 issues. Review
   3. ⏳ `faq/codegen/faq_client.md`: 26 issues (12 + 14 client runtime rows). Review
   4. ⏳ `faq/faq_auth.md` (new) + `server/authentication.md` (new): 13 issues. Review
   5. ⏳ `faq_swagger`, `faq_setup`, `faq_spec`, `faq_testing`, `faq_documenting`, install pages, `middleware.md`,
      `requirements.md`: 22 issues. Review
4. 📝 Runtime answers (17) [📚]: compare with the runtime doc site, append the missing parts there, link from our FAQ
5. ✅ Close-out: 4 commits on `doc-issues` (8dce11d4d, 785e7f0ca, c8bf35050, 22fe08b78, rebased on 920e11a8a) close 142 issues; 7 CODE stay open
6. 🔍 CODE items (7): park, see Appendix B

## Actions

1. ✅ **Doc bug in `server.md`** (fixed: `server.md#security-considerations` uses `setupGlobalMiddleware`): `#security-considerations` and `#disabling-the-api-documentation` put auth in
   `setupMiddlewares`, which does not wrap `/docs` or `/swagger.json`. Use `setupGlobalMiddleware`. Found by triage
   (#2889); fix with item 2.2.
2. ✅ Pilot: `faq_server.md` entries + `server-configuration.md` written, probes in scratch `pilot/` and `wild/`. Review.
3. ✅ Verify every `unsure` row before writing it (≈25 rows): check the code, or regen a probe as in the previous round.
   Known stale maintainer answers: #1941 (`allOf` + `$ref` now embeds), #2518 (`x-go-nullable` does not exist),
   #2378 (`readOnly` is enforced by `ContextValidate`), #1433 (client `authInfo`), #1682 (`--with-context` gone,
   tracing is OpenTelemetry), #2250 (`GOPRIVATE` takes no scheme), #1634 (`generate markdown` exists).
4. 📝 Build check after each file: `hugo --source hack/doc-site/hugo --config hugo.yaml,goswagger.yaml --themesDir
   <doc-new-doc-site worktree>/hack/doc-site/hugo/themes -d <scratch>`. This worktree has no `hugo-relearn` theme copy.
5. ✅ Runtime doc site: committed (fe16826, db0b595) in go-openapi/runtime worktree `.worktrees/doc-fix-runtime-docs` (branch
   `doc/fix-runtime-docs`), 12 pages, build clean, uncommitted. Original findings: 4 pages are wrong, not just incomplete (see [doc-issues-runtime-gaps.md](doc-issues-runtime-gaps.md)):
   - `usage/server/security.md#reading-the-principal-back`, `examples/auth/custom-authorizer.md`: a `Builder` middleware
     reads `nil` from `SecurityPrincipalFrom(r)` before `next.ServeHTTP`, and the principal only after it returns, because
     the generated handler copies the request in place (`*r = *aCtx`). A global middleware always reads `nil`. The
     untyped API (`newSecureAPI`) likely returns `nil` even after: not probed. Cause of #1472 (auth agent probe)
   - `tutorials/media-types.md`: no `*/*` consumer is registered by default in `client.New`
   - `usage/server/security.md`: `untyped.API.AddAuth` does not exist, it is `RegisterAuth`
   - `usage/client/tracing.md`: `WithOpenTelemetry` returns `runtime.ContextualTransport`
   Missing in `usage/client/transport.md`: the `*http.Client` is built on the first call; `TLSTransport`/`TLSClient`
   drop `Proxy`, so `HTTP_PROXY` is ignored (#2970).
   Also wrong (client agent): `usage/client/transport.md#timeouts` says `DefaultTimeout` is not wired up; it is
   (`prepareRequest` calls `req.SetTimeout`). `tutorials/faq.md` APIError body: readable by wrapping `op.Reader`.
   To add: `usage/server/pipeline.md`, `LookupRoute`/`RouteInfo` need the router built by `RoutesHandler`/`APIHandler*`;
   `pipeline.md` builder does not wrap `/docs`, `/swagger.json`; `doc-ui.md`, overriding a generated server's `/docs`. Coverage: 10 covered, 11 partial, 3 missing, 4 go-swagger side.

## Achievements

- ✅ FAQ round written by 4 agents + pilot (2026-12-06): all 149 issues accounted for (answered on the site, CLOSE or
  CODE); every answer checked against generated code or a probe; Hugo build clean. Also fixed: `server.md` doc-UI and
  security snippets (wrong middleware hook), `external-types.md` `noValidation` example, docker ghcr image name

- ✅ Runtime gap analysis for the 28 auth and runtime rows (2026-12-06) ⭐⭐

- ✅ Triage of 149 issues into verdicts and targets (2026-12-06) ⭐⭐
  - every row has a concrete answer or `no answer`; stale and unsure answers flagged
  - companion table [doc-issues-triage.md](doc-issues-triage.md), grouped by target file

---

## Appendix A: decisions (2026-12-06)

1. ✅ **New `faq/faq_auth.md`**: yes.
2. ✅ **Runtime answers**: check each against the runtime doc site (go-openapi/runtime). Append what is missing there,
   then link from our FAQ.
3. ✅ **Closing issues**: the commit message lists `* close #N` for each issue the commit answers. No GitHub comments.
4. ✅ **Stale old FAQ entries**: fix them in this round.

## Appendix B: CODE items (parked)

| # | Problem |
|---|---|
| 2380 | ✅ fixed in #3565 (handler and auth guards dropped from `configureapi.gotmpl`) |
| 2755 | ➡️ moved to `go-swagger-defects.md` item 1 (still reproduces 2026-12-07) |
| 2044 | ⛔ not a defect: works on v0.36.8 and master (rechecked 2026-12-07); answer and close |
| 2781 | ✅ not a defect: FAQ entry in #3566 (`--copyright-file` with `+build pro`) |
| 1561 | ➡️ moved to `go-swagger-defects.md` item 6 (⛔ v2) |
| 2132 | ➡️ `go-swagger-defects.md`, feature requests appendix |
| 2780 | ➡️ `go-swagger-defects.md`, feature requests appendix |
| ✅ 2970 | runtime: `TLSTransport`/`TLSClient` dropped the proxy and the `http.DefaultTransport` timeouts. Fixed in runtime v0.33.6 (#569); go-swagger master 920e11a8a pulls it in. `faq_client.md` TLS and proxy entries updated |
| 1086, 2267 | runtime (issues closed by Fred): `consumes: ["*/*"]` always fails with 500 "no consumer registered" (probe `wild/`). ➡️ runtime plan, listed in runtime `.claude/plans/references/router-panics.md` |
| — | P1, parked: runtime: a handler from `api.HandlerFor` panics (nil router in `Context.LookupRoute`) unless `api.Serve` ran first. Diagnostic: runtime `.claude/plans/references/router-panics.md` |
| — | P2, parked: generated API: `AddMiddlewareFor` calls `Init()`, which freezes the handler table; a handler assigned later is ignored. Same diagnostic. ➡️ also `go-swagger-defects.md` item 5 |
| — | P3, parked: runtime: `middleware.NewContext(doc, api, nil)`: `LookupRoute`/`RouteInfo` panic until `RoutesHandler` builds the router (same root as P1). Same diagnostic |
| — | runtime: `client-middleware/opentracing.WithOpenTracing` returns `runtime.ClientTransport` (no `SubmitContext`); current generated clients take `runtime.ContextualTransport`, so they reject it |
| — | runtime: untyped API (`ServeWithBuilder`): a `Builder` middleware never sees the principal (`newSecureAPI` passes a new request down); inside `Authorizer`, `SecurityPrincipalFrom(r)` is nil (stored after the authorizer accepts) |
| — | ➡️ `go-swagger-defects.md` item 3: codegen (minor): apiKey `Validate()` names the missing auth function after the header (`XAPIKeyAuth`), not the field (`KeyAuth`), `builder.gotmpl:280` |
| — | ➡️ `go-swagger-defects.md` item 2: codegen: on a property, `format: date-time` + `x-go-type` + `hints.noValidation` still emits `validate.FormatOf(..., m.X.String())`; every non-zero `time.Time` fails (`external-types.md` example fixed by dropping `format`) |

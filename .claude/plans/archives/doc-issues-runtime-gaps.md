# Runtime doc gaps for the faq_auth + RUNTIME triage rows

Scope: the 11 rows of "faq/faq_auth.md (new)" and the 17 rows of "RUNTIME" in
`.claude/plans/doc-issues-triage.md`. Runtime pages are relative to
`go-openapi/runtime/docs/doc-site/` (published at `https://go-openapi.github.io/runtime/<path>/`).
go-swagger pages are relative to `docs/doc-site/` in go-swagger.

Every runtime identifier named below was checked in the runtime source at HEAD.

Status counts: COVERED 10 · PARTIAL 11 · MISSING 3 · GO-SWAGGER 4 (28 rows).
Rows with a go-swagger side as well carry a "+ go-swagger:" note; the status is the runtime one.

## Table

| # | Topic | Status | Runtime page#heading, or go-swagger page | Missing content / notes |
|---|---|---|---|---|
| 1040 | Request access in server auth | PARTIAL | `usage/server/security.md#the-user-supplied-callback` | The page lists only the `BasicAuth`/`APIKeyAuth`/`BearerAuth` (+`*Ctx`) constructors. Add `security.HTTPAuthenticator(func(*http.Request) (bool, any, error))` and `security.ScopedAuthenticator(func(*security.ScopedAuthRequest) (bool, any, error))` (`ScopedAuthRequest.Request`, `.RequiredScopes`): they give the callback the raw request, and you can wrap a built-in authenticator inside them (`security.APIKeyAuth(name, in, fn).Authenticate(r)`). + go-swagger: `faq/faq_auth.md` + `use-cases/codegen/server/stuff-server.md#wiring-authentication` for the generated `api.APIKeyAuthenticator`/`BearerAuthenticator`/`BasicAuthenticator` fields. **Stale in triage answer:** `security.HttpAuthenticator` is deprecated; use `security.HTTPAuthenticator`. |
| 1433 | Client auth with several schemes | COVERED | `usage/client/auth.md#compose-auths--combine-multiple-writers`; `usage/examples/auth/client-side.md#composing-multiple-credentials` | + go-swagger: `use-cases/codegen/client/client.md#authentication` must show the `authInfo runtime.ClientAuthInfoWriter` argument and link to the runtime `Compose` section. **Stale (maintainers, 2018 and 2024):** "use the principal flag". `client.gotmpl` adds `authInfo` whenever the operation is `.Authorized`, with or without `-P`. |
| 1674 | Log requests missing API key | GO-SWAGGER | `faq/faq_auth.md` (new) | Answer = middleware in `setupGlobalMiddleware` of `configure_{name}.go`. Runtime facts to cite: `usage/server/security.md#apikeyauth--header-or-query` (an empty key returns `(false, nil, nil)`, so your callback never runs) and `tutorials/faq.md#can-i-run-authentication-on-requests-that-dont-match-a-route`. |
| 1972 | Add header to every request | PARTIAL | `usage/client/transport.md#constructors` | No recipe for a header-injecting `http.RoundTripper`. `transport.md` says "instrumented round-tripper" but shows none, and does not warn that `Runtime` builds its `*http.Client` from `rt.Transport` lazily on the first submit (`ensureClient`, `clientOnce`): set `rt.Transport` before the first call, and with `NewWithClient` `rt.Transport` is ignored (set the client's own `Transport`). Also mention that `rt.DefaultAuthentication = runtime.ClientAuthInfoWriterFunc(...)` with `r.SetHeaderParam` adds any header without a RoundTripper. + go-swagger: `faq/codegen/faq_client.md#can-we-set-a-user-agent-header` already shows the RoundTripper. |
| 2175 | Client OAuth token refresh | COVERED | `usage/examples/auth/client-side.md#refreshing-oauth2-tokens` | Shows an `oauth2.TokenSource` wrapped in `runtime.ClientAuthInfoWriterFunc`. + go-swagger: link from `faq/faq_auth.md`. |
| 2203 | Bearer auth in Swagger 2.0 | COVERED | `usage/examples/auth/bearer-jwt.md#spec` (+ `#token-sources-in-order`) | Declares `type: oauth2` and says the URLs are documentary only. The `type: apiKey, in: header, name: Authorization` alternative is not mentioned (optional one-liner). |
| 2243 | Basic auth from generated client | COVERED | `usage/client/auth.md#basicauthuser-password--rfc-7617`; `#where-to-attach-it` | + go-swagger: each generated tag package also has `NewClientWithBasicAuth(host, basePath, scheme, user, password)` (`client.gotmpl:38`). |
| 2521 | Bearer token on generated client | GO-SWAGGER | `use-cases/codegen/client/client.md#authentication`; `faq/faq_auth.md` | The runtime side (`DefaultAuthentication`) is covered in `usage/client/auth.md#where-to-attach-it`. The go-swagger side: without `securityDefinitions` there is no `authInfo` argument; `NewClientWithBearerToken` exists per tag package. **Stale (casualjim 2021):** "generate with the principal flag" (see #1433). The "missing Submit method" error in the thread now reads "missing SubmitContext method": generated `New` takes `runtime.ContextualTransport`, so a custom transport must implement `SubmitContext`. |
| 2702 | Bearer token in annotations | GO-SWAGGER | `faq/specgen/faq_spec.md`; `faq/faq_auth.md` | codescan grammar (`SecurityDefinitions:` in `swagger:meta`, `Security:` in the route). Nothing for runtime. |
| 2889 | Protect docs UI with auth | GO-SWAGGER | `use-cases/codegen/server/server.md#security-considerations` (fix) + `#disabling-the-api-documentation`; `faq/faq_auth.md` | Runtime fact that go-swagger should cite: `Context.APIHandlerWithUI` returns `docui.UseSpec(ui(RoutesHandler(builder)))` (`middleware/context.go:614`), so the `Builder` (= `setupMiddlewares`) wraps the routes only, never `/docs` or `/swagger.json`. Optional runtime one-liner in `usage/server/pipeline.md#composing-extra-middleware--builder` saying so. |
| 2923 | Path param in authorization | PARTIAL | `usage/examples/auth/custom-authorizer.md#variations` | Add a variation: per-tenant check from a path parameter with `middleware.MatchedRouteFrom(r).Params.Get("tenant_id")` inside the `runtime.AuthorizerFunc` (route params are set by the router before `Authorize`; body params are not bound yet, which the page already says). + go-swagger: set `api.APIAuthorizer` in `configure_{name}.go`. |
| 129 | Document the untyped server | COVERED | `usage/server/pipeline.md#untyped--middlewareserve--servewithbuilder`; `usage/examples/_index.md` (every example uses `untyped.NewAPI`) | + go-swagger: link from the NOTE in `use-cases/codegen/server/server.md#generate-a-server-from-a-swagger-spec`. **Stale in runtime:** `usage/server/security.md#composing-schemes--routeauthenticators` says "untyped APIs via `untyped.API.AddAuth`"; no such method, it is `RegisterAuth` (and `RegisterAuthorizer`). |
| 1240 | TLS config for https client | COVERED | `usage/client/transport.md#tls--tlsclientauth-and-tlsclientoptions`; `tutorials/faq.md#how-do-i-disable-tls-certificate-verification` | `transport.md` shows `TLSClientAuth` only; the shortcuts `client.TLSTransport(opts)` and `client.TLSClient(opts)` appear only in the FAQ (optional mention). + go-swagger: new entry in `faq/codegen/faq_client.md` linking there. |
| 1244 | Client "no consumer" for image/png | PARTIAL | `tutorials/faq.md#how-do-i-register-custom-mime-types-eg-applicationproblemjson` | Registration is covered. Missing: the catch-all `rt.Consumers["*/*"] = runtime.ByteStreamConsumer()`, which `resolveConsumer` uses after a lookup miss. **Wrong in runtime:** `tutorials/media-types.md#failure-modes-worth-knowing` says "the default-map registers `runtime.ByteStreamConsumer` there [at `*/*`]"; `client.New` registers no `*/*` entry (only `application/octet-stream`). + go-swagger: generated `TransportConfig.WithConsumers(map)` merges into the transport (`facade.gotmpl:120`). **Stale (thread):** casualjim's snippet uses `net.Dialer.DualStack` (deprecated). |
| 1472 | Log the authenticated principal | PARTIAL | `tutorials/faq.md#how-do-i-share-context-values-across-middlewares-when-using-an-external-router` | The holder-pointer recipe there answers the nil case. **Wrong in runtime:** `usage/server/security.md#reading-the-principal-back` and `usage/examples/auth/custom-authorizer.md#reading-the-principal--scopes-elsewhere` say middleware mounted via `Builder` can read `SecurityPrincipalFrom(r)`. It cannot: `RoutesHandler` wraps `NewOperationExecutor` with the builder, and auth runs later inside `route.Handler` on a derived request, so the builder sees `nil`. Fix both pages: principal is readable in the operation handler, the `Authorizer`, and the `Responder`; for outer logging use the FAQ holder recipe. |
| 1682 | Tracing context on client requests | COVERED | `usage/client/tracing.md#wire-it-up--withopentelemetry`; `usage/client/requests.md#submit-vs-submitcontext` | Header injection without OTel = #1972 gap. **Stale (thread):** `--with-context` is gone (generated `XxxContext(ctx, ...)` methods instead); ShiRaTo13's `.WithOpenTracing()` is deprecated and returns an OTel transport. **Stale in runtime:** `tracing.md` gives `WithOpenTelemetry(...) runtime.ClientTransport`; the code returns `runtime.ContextualTransport`. |
| 1910 | Client-side TLS certificate | COVERED | `usage/client/transport.md#tls--tlsclientauth-and-tlsclientoptions` | `setupMutualTLS` snippet: `TLSClientAuth` + `NewWithClient`. |
| 1929 | "not supported by the TextConsumer" | MISSING | `tutorials/faq.md` → new `### Why do I get "… is not supported by the TextConsumer"?` under `## Client` | The client picks the consumer from the response `Content-Type`, not from the spec's `produces` (`resolveConsumer`). A `text/plain` reply goes to `runtime.TextConsumer`, which fills only a `*string` or an `encoding.TextUnmarshaler`, so a struct target fails. Fix the server's `Content-Type`, or remap on your side: `rt.Consumers["text/plain"] = runtime.JSONConsumer()`. Use `rt.SetDebug(true)` (or `DEBUG=1`) to see the wire header. Link `tutorials/media-types.md#client-side--inbound-responses`. |
| 2015 | Add header via RoundTripper | PARTIAL | `usage/client/transport.md` (same gap as #1972) | `NewHTTPClientWithConfig` is a go-swagger shortcut; the runtime answer is `rt := client.New(...)`, `rt.Transport = myRoundTripper`, then the generated `New(rt, nil)`, with the lazy-client caveat. |
| 2135 | JSON body read by TextConsumer | MISSING | same new FAQ entry as #1929 | Dup of #1929 (mock server sent `text/plain`). |
| 2185 | Download text/plain in client | MISSING | `usage/core/content-types.md` → new `## What each consumer decodes into` (after `#built-in-factories`) | Table of accepted targets: `TextConsumer` → `*string`, `encoding.TextUnmarshaler`; `ByteStreamConsumer` → `io.Writer` (io.Copy), `encoding.BinaryUnmarshaler`, `*[]byte`, `*string`; `JSONConsumer` → any `json.Unmarshal` target. A streamed download into an `io.Writer` with a `text/plain` reply needs `rt.Consumers["text/plain"] = runtime.ByteStreamConsumer()`. Cross-link from `usage/examples/content-types/streaming-bodies.md#client--sending-and-receiving-streams`. |
| 2320 | TLS client certificates | COVERED | `usage/client/transport.md#tls--tlsclientauth-and-tlsclientoptions` | **Stale (casualjim 2020):** snippet calls `transport.New(host, basePath, schemes, httpClient)`; `New` takes 3 args, it is `NewWithClient`. `tls.Config.BuildNameToCertificate` is deprecated. Triage answer is right on `NewWithClient`; note `TLSClientAuth` returns a `*tls.Config`, not a transport. |
| 2324 | DEBUG changes connection reuse | PARTIAL | `usage/client/transport.md#debug-logging`; `tutorials/keep-alive.md#how-the-runtime-wires-this` | `EnableConnectionReuse` is covered (`transport.md#keepalive--enableconnectionreuse`, `keep-alive.md#the-misnomer--runtimeenableconnectionreuse`). Missing: debug mode reads the full response body (`dumpResponse` → `httputil.DumpResponse(res, true)`, except for `application/octet-stream`), so the connection returns to the pool only in debug mode. `keep-alive.md` item 3 ("`SetDebug(true)` does not affect keep-alive at all") is misleading on that point. Also document `Runtime.Trace` (field exists, no doc page mentions it): it logs idle-pool reuse per request. |
| 2607 | gzip in client/server | PARTIAL | `usage/examples/middleware/compression.md#client-side` | Server and client sides are covered. Add one sentence: `net/http` decodes gzip only when it set `Accept-Encoding` itself; if you set the header (for example by declaring it as a spec header parameter), you get the raw gzip body. + go-swagger: `use-cases/codegen/customization/middleware.md` for the `setupGlobalMiddleware` wiring. |
| 2668 | Favicon on docs UI | PARTIAL | `usage/standalone/doc-ui.md#common-options` | The page lists `WithSwaggerUIOptions(opts)` but not the fields of `docui.SwaggerUIOptions`. Add them: `Favicon16`, `Favicon32` (set both: if either is empty, both revert to the unpkg defaults), `SwaggerPresetURL`, `SwaggerStylesURL`, `OAuth2CallbackURL`. Redoc and RapiDoc have no favicon option; use `WithUITemplate`. + go-swagger: generated `UseSwaggerUI()` calls `APIHandlerSwaggerUI(builder)` with no options, so a favicon needs `docui.UseSwaggerUI(docui.WithSwaggerUIOptions(...))` in `setupGlobalMiddleware`. |
| 2726 | Custom headers and response headers | PARTIAL | request side: `usage/client/transport.md` (#1972 gap); response side: `usage/client/requests.md` → new `## Reading response headers the spec does not declare` | Wrap `op.Reader` with `runtime.ClientResponseReaderFunc(func(resp runtime.ClientResponse, c runtime.Consumer) (any, error) { h := resp.GetHeader("X-Amzn-Trace-Id"); ...; return orig.ReadResponse(resp, c) })`, or replace the whole reader with `rt.SetResponseReader(client.ClientResponseFunc)` (you implement `runtime.ClientResponse`, since `newResponse` is unexported). Declared response headers already land on the generated response struct. + go-swagger: the generated `ClientOption func(*runtime.ClientOperation)` is where you install the `Reader` wrapper per call. |
| 2851 | Download zip in client | COVERED | `tutorials/faq.md#how-do-i-register-custom-mime-types-eg-applicationproblemjson` (ByteStreamConsumer for `application/pdf`); `usage/examples/content-types/streaming-bodies.md#client--sending-and-receiving-streams` | + go-swagger: `faq/codegen/faq_client.md` for `Content-Disposition` as a declared response header and the `io.Writer` argument. The follow-up (one media type for both JSON and streaming) stays unanswered. |
| 2970 | HTTP_PROXY ignored | PARTIAL | `usage/client/transport.md#proxy` | Add: `http.ProxyFromEnvironment` reads `HTTP_PROXY` for `http://` URLs only and `HTTPS_PROXY` for `https://`, honours `NO_PROXY`, and never proxies `localhost`/loopback. And: `client.TLSTransport`/`TLSClient` (and the page's own `setupMutualTLS` snippet) build a bare `&http.Transport{TLSClientConfig: cfg}` with no `Proxy`, so env proxies are ignored there; set `Proxy: http.ProxyFromEnvironment` yourself. (Maintainer hinted at the TLS case in the thread.) |

## To-do by runtime file (PARTIAL and MISSING, plus runtime errors found)

### `usage/client/transport.md`
- New `## Custom RoundTripper — headers on every request` (#1972, #2015, #2726 request side, #1682 non-OTel):
  `rt.Transport = myRoundTripper` after `client.New`; `Runtime` builds its client from `rt.Transport` on the first submit, so set it before; with `NewWithClient` set the `*http.Client`'s `Transport` instead. Alternative: a `runtime.ClientAuthInfoWriterFunc` on `rt.DefaultAuthentication` calling `r.SetHeaderParam`.
- `## Proxy` (#2970): scheme split of `HTTP_PROXY`/`HTTPS_PROXY`, `NO_PROXY`, localhost skip; `TLSTransport`/`TLSClient`/`setupMutualTLS` drop `ProxyFromEnvironment`.
- `## Debug logging` (#2324): debug dumps read the whole body, which lets the connection return to the pool; add `Runtime.Trace` (connection-level narration, including idle-pool reuse).
- Optional (#1240): mention `TLSTransport` / `TLSClient` shortcuts in the TLS section.

### `tutorials/keep-alive.md`
- `## How the runtime wires this` item 3 (#2324): qualify "SetDebug does not affect keep-alive": it does not touch TCP keepalive, but the body read by the dump changes connection reuse.

### `tutorials/faq.md`
- New `### Why do I get "… is not supported by the TextConsumer"?` under `## Client` (#1929, #2135).
- `### How do I register custom MIME types…` (#1244): add the `rt.Consumers["*/*"] = runtime.ByteStreamConsumer()` catch-all.

### `tutorials/media-types.md`
- `### Failure modes worth knowing` (#1244): remove "the default-map registers `runtime.ByteStreamConsumer` there"; `client.New` registers no `*/*`.

### `usage/core/content-types.md`
- New `## What each consumer decodes into` (#2185): accepted targets per consumer; `text/plain` download into `io.Writer` → `ByteStreamConsumer`.

### `usage/client/requests.md`
- New `## Reading response headers the spec does not declare` (#2726): wrap `op.Reader` with `runtime.ClientResponseReaderFunc`, or `rt.SetResponseReader`.

### `usage/client/tracing.md`
- `## Wire it up` (#1682): signature returns `runtime.ContextualTransport`, not `runtime.ClientTransport`.

### `usage/server/security.md`
- `## The user-supplied callback` (#1040): add `HTTPAuthenticator` and `ScopedAuthenticator` (raw `*http.Request` access; wrap a built-in authenticator).
- `## Composing schemes` (#129): `untyped.API.AddAuth` → `RegisterAuth`.
- `## Reading the principal back` (#1472): `Builder` middleware runs before auth and sees `nil`; readable in handler, `Authorizer`, `Responder`; link the FAQ holder recipe.

### `usage/examples/auth/custom-authorizer.md`
- `## Variations` (#2923): tenant check with `middleware.MatchedRouteFrom(r).Params.Get("tenant_id")`.
- `## Reading the principal & scopes elsewhere` (#1472): same `Builder` error as `security.md`.

### `usage/standalone/doc-ui.md`
- `## Common options` (#2668): list `docui.SwaggerUIOptions` fields; `Favicon16` + `Favicon32` both required; Redoc/RapiDoc via `WithUITemplate`.

### `usage/examples/middleware/compression.md`
- `## Client-side` (#2607): setting `Accept-Encoding` by hand turns off transparent gzip decoding.

### `usage/server/pipeline.md` (optional)
- `## Composing extra middleware — Builder` (#2889): the builder wraps the routes only; `APIHandler*` serve the UI and the spec outside it.

## Stale maintainer answers (for the go-swagger FAQ writers)
- #1433, #1972, #2521: "generate with the principal flag" to get `authInfo`. Wrong today: `authInfo` comes from `.Authorized`.
- #1040 (triage answer): `security.HttpAuthenticator` is deprecated → `security.HTTPAuthenticator`.
- #1682: `--with-context` removed; `WithOpenTracing` deprecated (OTel underneath; OpenTracing moved to `client-middleware/opentracing`).
- #2320: `transport.New(..., httpClient)` → `NewWithClient`; `BuildNameToCertificate` deprecated.
- #1244: `net.Dialer.DualStack` deprecated.
- #2521: generated `New` takes `runtime.ContextualTransport`; custom transports need `SubmitContext`.

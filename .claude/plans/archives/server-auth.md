> [!NOTE]
> **Archived 2026-12-13** — done. The last appendix (introspection and JWT checkers) is for the release after v0.38.0: see "Next release" in the release plan.
> Last revision: 2026-12-13 — A merged (runtime#577), pinned (`24ca7242f`). C prototype reviewed: [server-auth-prototype/](server-auth-prototype/)
> Q5–Q9 decided: all proposals accepted.
> C done: runtime helpers (runtime#578), pinned `22fe0c98f`; `--with-auth` committed (`a203765c7`); scope order fix (`ae69e6fd5`).
> D coded (`--with-auth-request`, proposals confirmed by Fred), committed (`6d8fa32b4`).
> D21 fixed (`a141ed7a1`). **Next**: the client `auth.go` (step 1.2 of the release plan)
> 2026-12-11 (evening) — Q1–Q4 decided by Fred (appendix); part D added (request knob). No code yet.
> 2026-12-11 — first draft for review

# Server authentication: less boilerplate in generated servers

## Summary

Steps 1.3 and 1.4 of [release-v0380.md](../release-v0380.md). Four parts:

* **A. runtime**: send `WWW-Authenticate` on 401 and 403 for every scheme (#2647), fix two defects found on the way
* **B. go-swagger, default output**: auth functions that get the request context (#2070). Additive, no option
* **C. go-swagger, opt-in**: a generated `auth.go` that wires runtime helpers, so the user writes only "who is this
  credential?". The helpers check the scopes and compare keys
* **D. go-swagger, opt-in**: a generation option that passes the `*http.Request` to the auth functions

A and B close issues. D builds on B. C needs a prototype before we settle its shape. A and the helpers of C go in the held runtime release.

## Context

### Today

For each scheme the API has a field (`api.KeyAuth`), and `configure_{name}.go` sets a stub that returns 501. The user
replaces each stub and has to: compare keys in constant time, choose 401 or 403, check the scopes, and set
`WWW-Authenticate` where needed. A forgotten scope check is silent: the `scopes` argument is just ignored.

Runtime already has `BasicAuthCtx`, `APIKeyAuthCtx`, `BearerAuthCtx`, but generated code never uses them. The documented
workaround replaces `api.APIKeyAuthenticator` as a whole.

### Probe (2026-12-11)

Server generated on `release-v038` (runtime b953530), one operation per scheme:

| Request | Status | `WWW-Authenticate` |
|---|---|---|
| basic: no or bad credential | 401 | `Basic realm="API"` |
| key: no credential | 401 | none |
| bearer: no credential | 401 | none: RFC 6750 requires one (#2647) |
| bearer: bad token / missing scope | 401 / 403 | none |
| basic or bearer: **good bearer, invalid parameter** | 422 | `Basic realm="API"` — ❌ defect R1 |
| key, `APIKeyAuthCtx` function that returns `nil, nil, err` | — | ❌ defect R2: panic, `nil context` |

* **R1**: `BasicAuth` marks the request when it does not apply. `respondWithError` then adds the header to any later error,
  even when another scheme accepted the request.
* **R2**: the three `…Ctx` authenticators call `WithContext(ctx)` with the context the user returned. Returning nil with an error is
  natural Go, and the credential comes from the client: any bad key panics the request. B would expose many more users to it.

### Out of scope

* #1687, order of schemes in an AND: needs ordered maps in `spec` (v2)
* JWT or OIDC validation, password hashing: the user brings the library. No new dependency in runtime
* Swagger 2.0 cannot declare cookies: #3111 gets an extension, see [cookie-auth.md](cookie-auth.md) (was: a doc recipe with the runtime's cookie `APIKeyAuth`)
* mTLS and the authorization code flow: steps 1.5 and 1.6

## Design

### A. Runtime: challenges

* Each authenticator records its challenge when it does not apply or fails. `respondWithError` writes the recorded challenges only for
  401 and 403 (fixes R1), one header per scheme.
* basic: `Basic realm="API"`, as today
* bearer: no token: `Bearer realm="API"`; invalid token: plus `error="invalid_token"`; 403: plus
  `error="insufficient_scope", scope="admin"`
* Built on 2026-12-13, with these details: `internal/challenge` keeps the challenges in the request context; each authenticator records the
  error code of its own error; when a scheme accepts the request all challenges are dropped, so `FailedBasicAuth` is empty too, and a 403 from the
  `Authorizer` has none; one challenge per scheme type; an error without a status keeps the challenges because a custom `ServeError` may map it
  to a 401; a header already set by a middleware wins; a nil principal counts as a rejection. Custom `HTTPAuthenticator` /
  `ScopedAuthenticator` functions send no challenge
* apiKey: nothing. There is no registered HTTP scheme for API keys
* a nil context from a `…Ctx` function means "keep the request's context" (fixes R2)
* `FailedBasicAuth` and `FailedBasicAuthCtx` keep working

### B. go-swagger: context variants (#2070)

One more field per scheme, nil by default, next to the existing one:

```go
KeyAuth    func(token string) (*models.Principal, error)
KeyAuthCtx func(ctx context.Context, token string) (context.Context, *models.Principal, error)
```

When `KeyAuthCtx` is set, `AuthenticatorsFor` uses it through `security.APIKeyAuthCtx`, and ignores `KeyAuth`. This is the
precedence rule casualjim suggested in #2070. `Validate()` accepts either one. Existing servers see no change, and the stubs stay.

`configure_{name}.go` has a commented example of the Ctx function after each stub. It only reaches new files: go-swagger never
overwrites this one.

**Flag `--with-auth-context`** ✅ (Fred, 2026-12-12: not specific to `--implementation-package`). For `generate server` and
`generate support`. It makes the context form the main one in the configure file:

* `configure_{name}.go`: the stub is `api.KeyAuthCtx`, and `api.KeyAuth` is the commented example. Without the flag, the reverse
* `auto_configure_{name}.go`: the `Authable` interface has `KeyAuthCtx`, `BasicAuthCtx`… instead of `KeyAuth`, `BasicAuth`…

The API type has both fields in all cases.

Without the flag, `Authable` does not change. `Impl.CustomConfigure(api)` runs after the auth functions are set and before `api.Serve`,
so it can still set `api.KeyAuthCtx` for some schemes only. Rejected: detecting an optional method with a type assertion, because a wrong
signature would be ignored without an error.

Corner case: a server that replaces `api.APIKeyAuthenticator` and also sets `KeyAuthCtx`: the Ctx field wins. Both are explicit
choices, documented in the field comment.

### C. go-swagger: opt-in `auth_{name}.go`

Prototype in [server-auth-prototype/](server-auth-prototype/): one spec, two servers with the same checks.

* `today/restapi/configure_tenants.go`: the checks with the `…Ctx` fields of B, 35 lines
* `proto/restapi/configure_tenants.go`: the same checks with the proposal, 19 lines
* `proto/restapi/auth_tenants.go`: the file to generate
* `security/checks.go`: the proposed runtime helpers
* `go test ./... -v` (with `GOWORK=off`) sends ten requests to both servers and compares the responses

**Generated.** `Authentication`, a struct with one typed function per scheme of the spec, and `configureAuth(api, Authentication)`, which sets the
`…Ctx` fields of B. It is regenerated each time. `configureAuth` panics at startup when a function is missing. Today nothing detects this:
the API defaults every function to a stub that returns 501, and generated code never calls `Validate()`.

**Runtime**, all generic on the principal:

* `CheckUserPass`, `CheckToken`, `CheckScopedToken`: turn the simple form into the `…Ctx` form. `CheckScopedToken` compares the granted and
  required scopes and returns the 403. The logic is in runtime, so a fix does not need to regenerate servers
* `StaticKeys`: constant-time lookup. It panics on an empty key, most often an environment variable that is not set

**Errors** keep the rule of today: `errors.Unauthenticated(...)` gives a 401, a plain error gives a 500. A database failure is then not seen as a
bad credential.

Without the option, nothing changes.

### D. go-swagger: opt-in access to the request

Decided: auth functions can get the whole `*http.Request`, behind a generation option. Without the option, B and C keep the context
form. Use: client IP, another header, TLS state. Confirmed by Fred on 2026-12-13:

* **Shape.** The option adds a third field per scheme, next to those of B:
  `KeyAuthRequest func(r *http.Request, token string) (context.Context, *models.Principal, error)`. It wins over `KeyAuthCtx`. Adding a
  field keeps one meaning per name; changing the signature of `KeyAuthCtx` would make the same code compile or not
  depending on the option.
* **Option name**: `--with-auth-request`, for `generate server` and `generate support`. `generate operation` does not write the API
* **Runtime**: ✅ no change needed (tested 2026-12-13). The generated code wraps `APIKeyAuthCtx` in a `HTTPAuthenticator` closure that has the
  request, and `BearerAuthCtx` in a `ScopedAuthenticator` one. The scheme name, the challenges and a restored body are kept. So the runtime
  release does not wait for D
* **With C** (Q9, decided): `r *http.Request` replaces `ctx` in all the functions of `Authentication`. `StaticKeys` and other ready-made
  checkers take a context: the user wraps them, `func(r, key) { return keys(r.Context(), key) }`
* **With `--with-auth-context`**: the request form includes the context, so the pair is rejected with an error
* **Document**: the parameters are not bound yet at this point, and a function that reads the body must restore it

## Trajectory

1. ✅ B, go-swagger: context variants, flag `--with-auth-context`
2. ✅ A, runtime: R2 (runtime#576), R1 and challenges (runtime#577)
3. ✅ C, prototype by hand, reviewed by Fred
4. ✅ D, request option
5. ✅ C, templates, option, docs

## Actions

1. ✅ Runtime: R2 (runtime#576), R1 and the challenges (runtime#577). Tests: the probe table, AND and OR requirements, anonymous access
2. ✅ go-swagger: B in `builder.gotmpl`, `configureapi.gotmpl`, `autoconfigureapi.gotmpl` (2026-12-12). Tests: `TestGenerateAndTest` fixture with the three schemes, typed and `any` principal,
   interface principal. Regen-diff: only `*_api.go` of specs with security changes
3. ✅ Docs `authentication.md`: the Ctx fields replace most of "Read the request in an authenticator"
4. ✅ C prototype: rewrite the server of `authentication.md` with the sketch, compare the code the user writes, list the runtime helpers
5. ✅ D: settle the open points above, then `builder.gotmpl`, the option, tests, docs
6. ✅ C for real: runtime helpers (PR), then template, option, tests, docs
7. ✅ Docs: describe the `WWW-Authenticate` headers in `authentication.md`
8. 📝 Release notes: `WWW-Authenticate` on 401 and 403 for bearer, `FailedBasicAuth` empty once another scheme accepts; new `…AuthCtx` fields; the two options

## Achievements

* ✅ B: three servers run in `TestGenerateAndTest` (typed principal, `any`, auto-configured). Regen-diff: only `configure_*.go` and
  `*_api.go` of specs with security change (2026-12-12)
* ✅ A: the probe table gives the planned headers on a generated server; 25 of the first 52 table cases fail without the change (2026-12-13)
* ✅ Probe of the current behaviour; R1 and R2 found (2026-12-11)

## Appendix: decisions (Fred, 2026-12-11)

* ✅ **Q1 — B goes in the default output.** It only adds fields; the stubs stay.
* ✅ **Q2 — B returns a context**, `(context.Context, P, error)`, as runtime does: the function can add values such as a trace or a
  tenant. **C uses the simple form**, `(P, error)`.
* ✅ **Q3 — auth functions can get the `*http.Request`, behind a generation option** (part D). The draft proposed not to; users asked for
  it in #2070.
* ✅ **Q4 — the `WWW-Authenticate` header is on by default** on 401 and 403, with a line in the release notes.
* ❌ Risk: #1687 stays. With an AND of two schemes the last principal wins, and the order is not the spec's.

## Appendix: decisions on C (Fred, 2026-12-13): all five proposals accepted

No generated tests for now.

* **Q5 — option name and file name.** Proposal: `--with-auth`, and `auth_{name}.go` next to `configure_{name}.go`. A plain `auth.go` is a name
  that users already have in `restapi/`, and we would overwrite it.
* **Q6 — struct or interface.** Proposal: the struct. `StaticKeys(...)` fits in a field. A missing function is found at startup, not at compile time.
  An interface fails at compile time, but needs a type with a method for each scheme.
* **Q7 — with `--implementation-package`.** Proposal: `Authable` takes the simple signatures, under the names `BasicCheck`, `KeyCheck`, `BearerCheck`, and
  `auto_configure_{name}.go` passes them to `configureAuth`. The implementation cannot return `Authentication`: that is an import cycle with `restapi`.
* **Q8 — together with `--with-auth-context`.** Proposal: reject the pair with an error. Both choose what the configure file contains.
* **Q9 — together with D.** Proposal: the functions take `r *http.Request` in place of `ctx`; `r.Context()` gives the context.

## Appendix: ready-made checkers from runtime (decided 2026-12-13, for the release after v0.38.0)

`--with-auth` makes a checker a plain function in a field of `Authentication`, so runtime (or any module) can supply it. `StaticKeys` is the first.

* 📝 token introspection (RFC 7662): standard library only, fits in `runtime/security`. Needs a cache and a timeout
* 📝 JWT with the issuer's keys (JWKS, OIDC discovery): needs a JOSE library, so a separate module, like `client-middleware/opentracing`
* The checker returns claims; the user gives a function `claims → (P, error)`
* The issuer and the audience are not in a Swagger 2.0 spec: the user configures them
* The authorization code flow (login redirect, callback) is not a checker: it stays an example, `go-swagger/examples/oauth2`, to refresh
* Tracked in [release-v0380.md](../release-v0380.md), "Next release"

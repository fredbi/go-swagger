> [!NOTE]
> **Archived 2026-12-13** — done (`28e7b3e96`).
> Last revision: 2026-12-13. Done: committed as `28e7b3e96` (runtime bump `58ce2422f`).

# Cookie authentication: `x-go-cookie` (#3111)

## Summary

Swagger 2.0 allows an API key in a header or in the query, not in a cookie. The extension `x-go-cookie` declares a cookie.
Generated servers read the key from the cookie, and generated clients send it there.

## Context

* #3111 asks for a session cookie next to a bearer token, whichever the caller sends.
* The runtime already reads and writes cookies: `security.APIKeyAuth(name, "cookie", ...)`, `client.APIKeyAuth(name, "cookie", ...)`,
  `credentials.APIKey` and `credentials.SessionCookies`. These are merged but not released.
* Today a user has to override `api.APIKeyAuthenticator` by hand (runtime recipe `cookieOrBearer`).

Checked on 2026-12-13, with the spec below:

* `swagger validate` accepts the extension.
* `swagger generate spec` keeps it when it is written in the `SecurityDefinitions` of a `swagger:meta`.
* The runtime tries the alternatives in order, and goes on after a failure: an expired cookie does not block a valid bearer token
  (`RouteAuthenticators.Authenticate`, read in the code, no test run yet).

## Design

### Spec

    securityDefinitions:
      bearer:
        type: apiKey
        in: header
        name: Authorization
      session:
        type: apiKey
        in: header
        name: Cookie
        x-go-cookie: sid      # the name of the cookie

    security:
      - bearer: []
      - session: []

A tool that does not know `x-go-cookie` sees a key in the `Cookie` header, which is true: its user types `sid=...`.

Alternative: `name: sid` with `x-go-cookie: true`. It is shorter and looks like `x-go-file: true`, but other tools then send a header
named `sid`, which the server does not read.

### Generator

`gatherSecuritySchemes` sets `In: "cookie"` and `Name: "sid"` on the `GenSecurityScheme`. Comments, client, CLI, markdown and custom
templates follow, because they already use these two fields.

`builder.gotmpl` changes. Today the generated `AuthenticatorsFor(schemes)` gets the schemes of the embedded spec when the server starts,
and reads `scheme.Name` and `scheme.In` from them. The generator now writes the two values in the code, for every API key scheme
(Fred: the spec is settled at codegen time). The output of all servers with an API key changes on that line; they behave the same.

Principal functions do not change: `SessionAuth(token string)`, and the `Ctx` and `Request` variants, get the value of the cookie.

Generation fails when `x-go-cookie` is:

* not a string, empty, or not a valid cookie name
* on a scheme other than `type: apiKey`, `in: header`, `name: Cookie` (Fred: the name MUST be `Cookie`)

### Client

With `--with-auth`, the field is `Session *credentials.Cache[string]`, as for any API key. A fixed value uses `credentials.Static`.

A real session needs a login. `credentials.SessionCookies` does it, but returns `[]*http.Cookie`, which does not fit the field.
Add to the runtime `credentials.SessionCookie(name, cfg) Source[string]`: same login, returns the value of one cookie, with its expiry.

A login that sets several cookies to send back, such as a session and a CSRF cookie, still takes `SessionCookies` and an explicit `authInfo`.

### Docs

* server and client authentication pages: the extension, and the cookie-or-bearer spec
* FAQ: "How do I accept a session cookie or a bearer token?"
* a warning on CSRF: browsers send cookies on their own, so use `SameSite`, or check the `Origin` in `SessionAuthRequest`
* the login and logout operations stay the user's: they set the cookie with a `Set-Cookie` response header

## Decisions (Fred, 2026-12-13)

* **Q1**: `name: Cookie` with `x-go-cookie: sid`. The header name is the true one, and any other name is an error.
* **Q2**: add `credentials.SessionCookie` to the unreleased runtime.

## Trajectory

1. ✅ Review this design
2. ✅ Runtime: `credentials.SessionCookie`, merged as runtime#580 (`a403711`). Bumped in `58ce2422f`
3. ✅ Generator: extension, `builder.gotmpl`, errors. `28e7b3e96`
4. ✅ Fixtures that run client and server: bearer, cookie, both, expired cookie with valid bearer, none; hostile cookie name [🏁]
5. ✅ Docs [📚]: server, client, FAQ, and the FAQ on OAuth2 refresh (#2891)

## Other auth issues (2026-12-13)

| Issue | State | Left to do |
|---|---|---|
| #2891 client credentials | code done: `--with-auth` + `credentials.ClientCredentials` | FAQ updated with #3111. Close after merge. The CLI flags stay parked |
| #3111 cookies | done, `28e7b3e96` | close after merge |
| #2070, #2647 | done | answer and close after merge |
| #2877 client certificate | done, `f9f21cf19`, [client-cert-auth.md](client-cert-auth.md) | close after merge |
| #1687 order of schemes in an AND | labelled `v2` | nothing in v0.38.0 |
| D22 `my-key` and `my_key` do not compile | open defect | not planned |

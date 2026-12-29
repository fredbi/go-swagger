> [!NOTE]
> **Archived 2026-12-13** — done. Example `prewired-auth` merges after v0.38.0 (release plan).
> Last revision: 2026-12-13 — design accepted by Fred, Q1–Q5 decided. Prototype that runs: [client-auth-prototype/](client-auth-prototype/).
> Done on `release-v038`: runtime pinned (`6d31a9842`, runtime#579), `generate client --with-auth` (`b693bca6a`).
> Example `prewired-auth` (client and server) in `go-swagger/examples`, branch `prewired-auth`, worktree `.worktrees/prewired-auth`.
> It can merge only after v0.38.0: the weekly regeneration uses go-swagger@master, which does not have the flags yet.

# Client authentication: `--with-auth` for generated clients

## Summary

Steps 1.1 and 1.2 of [release-v0380.md](../release-v0380.md). `generate client --with-auth` writes one more file,
`client/{name}_auth.go`. The user sets each credential once, and each operation sends only the credentials that its `security` asks for.

Without the flag, nothing changes. With it, the method signatures stay the same.

## Context

### Today

The user has two ways to authenticate:

1. Pass an `authInfo` writer on each call. The user looks up in the spec which scheme the operation needs, and retypes the name and
   location of the API key.
2. Set `DefaultAuthentication` once on the transport. It applies one writer to every operation.

With several schemes, the second way sends too much. `TestToday` in the prototype composes three credentials and calls five operations:

| Operation | `security` | Sent today | Sent with the proposal |
|---|---|---|---|
| `GET /health` | `[]`, public | bearer, key, query key | nothing |
| `GET /users` | `key` | bearer, key, query key | key |
| `GET /admin` | `service` or `basic` | bearer, key, query key | bearer |
| `GET /audit` | `service` and `query_key` | bearer, key, query key | bearer, query key |
| `GET /news` | `key` or anonymous | bearer, key, query key | key |

So a public operation gets every secret, and the key in the query lands in the server's access logs.

Runtime has had the parts since #570: `credentials.Cache` fetches, caches and refreshes a credential; `Basic`, `APIKey`, `OAuth2`
write it; `ClientCredentials` gets an OAuth2 token.

### A change from the runtime plan

`client-credentials.md` (step 10.3, runtime repo) left the choice of credentials per operation for v2, because it needed a new field in
`ClientOperation`. It does not: `ClientOperation` already has the method and the path, and the generator knows the requirements. A
generated wrapper around the transport sets `AuthInfo` before the call.

## Design

### What the user writes

```go
service := client.ServiceClientCredentials(os.Getenv("CLIENT_ID"), os.Getenv("CLIENT_SECRET"),
	client.WithOAuth2Scopes("read")) // optional

api := client.NewHTTPClientWithAuth(nil, nil, client.Authentication{
	Key:     credentials.Static(os.Getenv("TENANTS_KEY")),
	Service: credentials.New(credentials.ClientCredentials(service)),
})

api.Operations.ListUsers(params, nil) // sends the key
api.Operations.Admin(params, nil)     // sends the token, fetched once and refreshed when it expires
```

### What is generated

See `client-auth-prototype/client/tenants_auth.go`, the file to generate:

* `Authentication`: one `*credentials.Cache[T]` field for each scheme. `T` is `string` for `apiKey`, `credentials.UserPassword` for
  `basic`, `credentials.Token` for `oauth2`. The name matches the server's `--with-auth`
* `NewHTTPClientWithAuth(formats, cfg, auth)`: the usual constructor, with the credentials
* `NewAuthTransport(transport, auth)`: the wrapper alone, for users who build their own transport (OpenTelemetry, custom TLS)
* `ServiceClientCredentials(id, secret, opts...)`, for `flow: application` only: a `credentials.ClientCredentialsConfig` with the token URL of the
  spec. The user can change any field, such as a token URL that points to production
* `WithOAuth2Scopes(scopes...)`, also for `flow: application` only: an option of `ServiceClientCredentials`
* a table of the requirements of each operation, and the wrapper, both unexported

### Rules

* An `authInfo` passed on the call wins.
* Otherwise the wrapper takes the first alternative, in the order of the spec, for which all the credentials are set.
* If the spec accepts anonymous requests (`{}`), the wrapper still sends a credential when one is set.
* If no alternative is complete, the call fails before anything is sent.
* Operations without `security` are left alone.

### Runtime: one helper

`credentials.Static(value)` returns a `Cache` that always holds `value`. Without it, a fixed key takes a four-line function. An empty
value is an error on each request that needs it: usually an environment variable is not set. It is in `client-auth-prototype/static/`.

It would go in the held runtime release, as a small PR.

### Limits

* A `Cache` holds one token for all the scopes. Two tokens with different scopes need an explicit `authInfo`.
* An alternative that requires `basic` and `oauth2` together cannot work: both use the `Authorization` header, and the second one
  overwrites the first. Same as `Compose` today.
* `SetTransport` replaces the wrapper. Use `SetTransport(NewAuthTransport(t, auth))`.
* Two schemes whose names give the same Go name (`my-key`, `my_key`) do not compile. Servers have the same defect: D22.
* A 401 is not retried: `Cache.Invalidate` is there for that, and a retry belongs to the v2 client middleware.

### Changed while coding

* The wrapper is a function, `NewAuthTransport`, not a method `Transport` as in the prototype: a scheme named `transport` would give
  a field and a method with the same name.
* For an application named `authentication`, the client already has the type `Authentication`: the credentials are `ClientAuthentication`.

### Out of scope

* `generate cli`: parked, see [cli-polymorphism.md](../cli-polymorphism.md). The flags `--client-id` and `--client-secret` wait for that round.
* `accessCode`, `implicit`, `password` flows: the field takes a token, the user brings the login. Login is planned as an example, after v0.38.0.
* Cookies: Swagger 2.0 cannot declare them. `credentials.SessionCookies` with an explicit `authInfo` works.
* mTLS: step 1.5.

## Decisions (Fred, 2026-12-13)

* **Q1. Name**: `--with-auth`, as for `generate server`, and the file `{name}_auth.go`, next to `{name}_client.go`.
* **Q2. Wrapper**: in the generated file. An exported runtime function would fix an API that the v2 client middleware is meant to redesign.
* **Q3. No credential set for an operation**: fail before sending, with an error that names the operation and its schemes.
* **Q4. OAuth2 scopes**: none by default, because asking for all the scopes of the spec fails with `invalid_scope` when the client may
  not have them all. Fred asked for an option, `WithOAuth2Scopes`. The comment on the field lists the scopes; no constants.
* **Q5. `credentials.Static`**: goes in the held runtime release.

## Trajectory

1. ✅ Review this design (2026-12-13)
2. ✅ Runtime: `credentials.Static`, with tests and docs (push to the fork, Fred does the PR)
3. ✅ go-swagger: `clientAuth` template, flag on `generate client`, fixtures that run the client against a test server [🏁]
   * names: two schemes with the same Go name, an application named `authentication`
   * hostile spec: names, URLs and scope descriptions with Go code
   * without the flag: output identical
4. ✅ Docs [📚]: the client page, with a link to the runtime page on client auth (step 1.1), and the help pages

## Prototype

`client-auth-prototype/`: `./gen.sh <swagger binary>` generates the client, `GOWORK=off go test -race -v .` runs it.

* `client/tenants_auth.go`: the proposed file, hand-written
* `static/static.go`: the proposed runtime helper
* `auth_test.go`: today's behaviour, the proposal, and credentials that are missing or empty

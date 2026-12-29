> [!NOTE]
> **Archived 2026-12-13** — done (`f9f21cf19`).
> Last revision: 2026-12-13. Done: `f9f21cf19` (runtime bump `8033302df`).

# Client certificate as a credential: `x-go-client-cert` (#2877)

## Summary

The extension `x-go-client-cert` declares a security scheme satisfied by the client's TLS certificate. Operations require it in
`security`, like any other scheme. The spec says nothing more: the accepted authorities and certificates are set at run time.

This is a credential, not "mutual TLS per operation". We never call it that in the docs.

## Context

### What #2877 asks, and what we answer

The user has `--tls-ca` for the whole API, and wants mTLS on some operations only. Strictly, this is not possible: the TLS handshake
ends before the server knows the operation. Strict mTLS applies to a listener, so it takes two servers, with the spec split in two.

We do not build a second listener with redirects: clients would have to follow the redirect with their certificate and send the body
again, and it depends on many choices of the user's setup.

We offer the certificate as a credential. Two differences with strict mTLS, to write in the docs:

* a client without a certificate can connect, and reaches the HTTP layer
* the server asks every client for a certificate: a browser that has one may prompt its user

### Precedent

OpenAPI 3.1 has the security scheme `type: mutualTLS`, with no other field. Our extension maps to it directly.

### Checked on 2026-12-13

* `swagger validate` accepts the spec below.
* In Go, with TLS 1.2 and 1.3, a client that presents a certificate without its private key fails the handshake, even with
  `RequestClientCert`, which checks no authority. So a certificate in `r.TLS.PeerCertificates` belongs to the client; `VerifiedChains`
  also tells that our authority signed it.
* Two certificates from two authorities can have the same subject (`CN=same,O=Acme` in the test).
* A generated server with `VerifyClientCertIfGiven` behaves as expected on the open and the protected operations.

## Design

### Spec

    securityDefinitions:
      partner:
        type: apiKey
        in: header
        name: Client-Cert
        x-go-client-cert: true
      bearer: {type: apiKey, in: header, name: Authorization}

    paths:
      /transfers:
        get:
          security:
            - partner: []        # or partner + bearer in the same item, to require both

`Client-Cert` is the header of RFC 9440: a proxy that terminates TLS passes the client's certificate in it. Swagger 2.0 has no better
place: a certificate on a direct connection is in no header. A tool that does not know the extension shows an API key to type.

Generation fails when the value is not a boolean, or when the scheme is not `type: apiKey`, `in: header`, `name: Client-Cert`.
`false` is the same as no extension.

### Runtime (before its release)

    security.ClientCertAuth(check func(*x509.Certificate) (any, error), opts ...ClientCertOption) runtime.Authenticator
    security.ClientCertAuthCtx(...)                                        // same, with the context

By default it reads the certificate of the TLS connection only, and ignores the `Client-Cert` header:

| Connection | Result |
|---|---|
| no certificate, or plain HTTP | the scheme does not apply: next alternative, or 401 |
| certificate verified by the TLS layer (`VerifiedChains`) | `check` |
| certificate not verified (`RequestClientCert`) and no `WithClientCAs` | 401 |

Options, all set at run time:

* `WithClientCAs(pool)`: the authenticator verifies the certificate against this pool, for the client authentication usage. It allows
  one authority per scheme, and verifies certificates passed by a proxy. Then `configureTLS` sets `RequestClientCert`, so that the TLS
  layer does not reject the other authorities.
* `WithClientCertHeader(trusted func(*http.Request) bool)`: reads the `Client-Cert` header when the API is behind a proxy. See below.

A list of accepted certificates needs no option: `check` gets the whole certificate.

### Behind a proxy (Fred, point i)

We cannot know if the server is behind a proxy, so the header is off by default. Any client can write this header: accepting it from
an untrusted peer lets anyone impersonate anyone with a public certificate. RFC 9440 asks the backend to accept it only from a
trusted proxy, and the proxy to remove it from incoming requests.

So the option takes a function that recognizes the proxy, and panics when it is nil:

    security.WithClientCertHeader(func(r *http.Request) bool { return fromProxy(r.RemoteAddr) })

* Request from the proxy: only the header counts. The certificate of the connection, if any, is the proxy's own.
* Any other request: only the connection counts, and the header is ignored.
* No header: the scheme does not apply. Two headers, or a header that does not decode: 401.
* The proxy has verified the certificate. With `WithClientCAs`, we verify it again.
* `Client-Cert-Chain` holds the other certificates of the chain, without the client's own. We read it only with `WithClientCAs`, as
  intermediates to build the chain. They are never trusted as authorities: the chain must end at the pool. Without `WithClientCAs` it
  is ignored.

nginx, Envoy, Traefik and AWS use their own headers and formats. v0.38.0 reads RFC 9440 only. An option can
add another header later.

### The principal (Fred, point iii)

Opinion: the subject is the right default identity, but the function should get the certificate, not the subject.

* The principal has the type chosen with `-P`: the function must map the certificate to it, as for a token.
* The subject is unique only within one authority. With two authorities, the issuer matters too.
* Many certificates carry the identity in a SAN (DNS name, email, SPIFFE URI), and have an empty or meaningless subject.

So `check` gets `*x509.Certificate`, and the runtime has two helpers for the common case:

* `security.CertSubject(cert) string`: the subject as text (`CN=billing,O=Acme`), the principal to return without `-P`
* `security.StaticSubjects(map[string]P)`: a ready-made `check`, like `StaticKeys`, from subject to principal. An empty subject in the
  map is an error at each request, not a panic (Fred). The docs say to use it
  with one authority

### Generated server

`GenSecurityScheme` gets `IsClientCert`, and `IsAPIKeyAuth` is false. For the scheme `partner`:

| Flag | Field | Signature |
|---|---|---|
| none | `api.PartnerAuth` | `func(*x509.Certificate) (*models.Principal, error)` |
| none | `api.PartnerAuthCtx` | `func(context.Context, *x509.Certificate) (context.Context, *models.Principal, error)` |
| `--with-auth-request` | `api.PartnerAuthRequest` | `func(*http.Request, *x509.Certificate) (context.Context, *models.Principal, error)` |
| `--with-auth` | `Authentication.Partner` | `func(context.Context, *x509.Certificate) (*models.Principal, error)` |

`api.ClientCertOptions []security.ClientCertOption` holds the options. They apply to the three variants, unlike the `XxxAuthenticator`
fields, which the `Ctx` and `Request` variants bypass.

**`--tls-ca` does not change** (Fred). It sets mutual TLS on the transport. The extension declares a credential of the API. They are
independent:

| Setup | `--tls-ca` | Extension | What the user sets |
|---|---|---|---|
| mTLS for everyone, with no auth, basic auth, ... | yes | no | nothing more |
| mTLS for everyone, the certificate is also the identity | yes | yes | nothing more |
| certificate needed by some operations only | optional | yes | `tlsConfig.ClientAuth` in `configureTLS`: `VerifyClientCertIfGiven` with `--tls-ca`, or `RequestClientCert` with `WithClientCAs` |
| TLS ends at a proxy, which calls the API over plain HTTP | no | yes | `WithClientCertHeader` |

**The three ways to configure a server** (Fred) must all support the scheme, each with a fixture:

1. `configure_{name}.go` edited by hand: the stubs set `api.PartnerAuth` (or `Ctx`, `Request` with their flags)
2. `--implementation-package`: the implementation, possibly in an external package, has the method `PartnerAuth` (or `Ctx`, `Request`,
   `PartnerCheck` with `--with-auth`), with the certificate as argument
3. `--with-auth`: `Authentication.Partner`, wired with `security.CheckClientCert`. `security.StaticSubjects` fits the field

`api.ClientCertOptions` applies to all the client certificate schemes of the API: a generated server has one set of authorities. The runtime
allows one per scheme. It is set in `configureAPI` for 1 and 3, and in `CustomConfigure` for 2.

### Generated client

The certificate belongs to the connection: set it with `TLSClientOptions`, which exists. An `authInfo` cannot add it, so without
`--with-auth` there is nothing to generate.

With `--with-auth`, the wrapper chooses the first alternative whose credentials are set, so it must know if there is a certificate.
`Authentication.Partner` is a `bool`: "the transport has a client certificate". The wrapper sends nothing for it.

### Other templates

* stratoscale (`contrib`): same field as the default server
* CLI: no flag for this scheme. `generate cli` is parked
* Custom templates that only test `IsAPIKeyAuth`, `IsBasicAuth`, `IsOAuth2` generate no authenticator for this scheme. The runtime
  skips a scheme that has no authenticator (`RouteAuthenticator.Authenticate`, `middleware/router.go:211`). Tested: with `a` and
  `missing` required together, a request with `a` alone is accepted. This defect is already there. Our own templates always generate
  every scheme, so it takes custom templates or a hand-written `RoutableAPI`. Fix it before we ship: reject the request

### Docs

* server: "Use a client certificate as a credential", with the two differences with strict mTLS, the proxy, and one authority per scheme
* client: `TLSClientOptions` and the `bool` field
* FAQ for #2877: strict mTLS needs two servers; the certificate as a credential covers most needs
* replaces the docs staged on 2026-12-13 (`AddMiddlewareFor` recipe)

## Out of scope

* second listener, redirects
* revocation (CRL, OCSP): Go does not check it. The user does it in `check`
* headers of nginx, Envoy, Traefik, AWS

## Decisions (Fred, 2026-12-13)

* **Q1**: the check function gets the certificate. `CertSubject` and `StaticSubjects` are helpers.
* **Q2**: `--tls-ca` and the extension are independent. `--tls-ca` stays strict.
* **Q3**: RFC 9440 only. Other headers may come later, as options.
* **Q4**: a `bool` in the client's `Authentication`, although it breaks the symmetry with the other credentials.

## Follow-up

* ✅ `security.StaticKeys` returns an error for an empty key, like `StaticSubjects` (runtime#584, in v0.34.0).

## Trajectory

1. ✅ Review this design
2. ✅ Runtime: reject a request whose required scheme has no authenticator (runtime#581)
3. ✅ Runtime: `ClientCertAuth`, options, helpers, RFC 9440 parser [🏁]. Merged as runtime#582 (`067ebf9`)
4. ✅ Generator (`f9f21cf19`): extension, templates (server, `--with-auth`, client, stratoscale)
5. ✅ Fixtures `client_cert*_2877`: the three ways to configure a server, with each variant (8 in all), and the generated client [🏁]
6. ✅ Docs [📚]
7. ✅ Runtime bumped to `067ebf9` (`8033302df`)

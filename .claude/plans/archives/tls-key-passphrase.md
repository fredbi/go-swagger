> [!NOTE]
> **Archived 2026-12-13** — done (`84705904b`). Older encryption schemes only if users ask.
> Last revision: 2026-12-13. Done: `84705904b` (runtime bump `4bf23264d`).

# TLS private key with a passphrase (#1379)

## Summary

A generated server cannot load a private key protected by a passphrase. Add a helper in the runtime that decrypts the key, and a flag
in generated servers that gives the file holding the passphrase.

## Context

* The server loads `--tls-certificate` and `--tls-key` with `tls.LoadX509KeyPair`, **before** it calls `configureTLS`. An encrypted key
  fails there with an obscure ASN.1 error. Today's way out: do not use these two flags, declare your own, and set
  `tlsConfig.Certificates` in `configureTLS`.
* Generated clients have the same limit: `TLSClientOptions.Key` is documented as "unencrypted".
* The standard library does not read encrypted PKCS#8 keys, the format that OpenSSL 3 writes by default.

### Checked on 2026-12-13, with OpenSSL 3.0.13 and throwaway keys

| Command | Format | With the standard library only |
|---|---|---|
| `openssl genrsa -aes256`, `openssl pkcs8 -topk8` | PKCS#8, PBKDF2 + AES-CBC | decrypted by a 60-line prototype: `crypto/pbkdf2` is in the standard library |
| `openssl req -newkey` | PKCS#8, PBKDF2 + 3DES | needs `crypto/des`, same code |
| `openssl pkcs8 -topk8 -scrypt` | PKCS#8, scrypt | no: scrypt is in `golang.org/x/crypto` |
| `openssl rsa -traditional -aes256`, `openssl ec -aes256` | old PEM encryption (`Proc-Type: 4,ENCRYPTED`) | `x509.DecryptPEMBlock`, deprecated because the format is insecure |

### What a passphrase protects

It protects a key that is copied or backed up without its passphrase. It adds little when the passphrase is in a file next to the key.
The docs should say so: file permissions, or a secret manager, matter as much.

## Design

### Runtime

    security.LoadX509KeyPair(certFile, keyFile string, passphrase []byte) (tls.Certificate, error)

* Same as `tls.LoadX509KeyPair`, and also reads an encrypted PKCS#8 key: PBKDF2 with HMAC-SHA-256, SHA-384 or SHA-512, and AES-CBC.
  No new dependency.
* A key without encryption loads as usual: the passphrase is ignored.
* Clear errors: encrypted key without a passphrase, wrong passphrase, unsupported encryption.
* Everything else is refused: old PEM encryption, 3DES, HMAC-SHA1, scrypt. The error gives the command that converts the key:
  `openssl pkcs8 -topk8 -v2 aes-256-cbc -v2prf hmacWithSHA256 -in old.key -out new.key`. `openssl req -newkey` (3.0) writes 3DES, so it is refused.
* `security.X509KeyPair(certPEM, keyPEM, passphrase)`: same from memory, for a key that comes from a secret manager.
* Client: `TLSClientOptions.KeyPassphrase []byte`, next to `Key`.

### Generated server

New flag `--tls-key-passphrase-file`, environment variable `TLS_PRIVATE_KEY_PASSPHRASE_FILE`, for the three flag strategies. The server
reads the passphrase from this file, without its final line break, and calls `security.LoadX509KeyPair`.

* It fits Kubernetes and Docker secrets, and systemd credentials, which are files.
* There is no flag for the passphrase itself: every user of the machine can see it in the list of processes.
* `server.go` is the same for the three ways to configure a server (`configure_*.go`, `--implementation-package`, `--with-auth`), so all get it.
* Without the flag, the server behaves as today. `server.go` changes for everybody: one more option.

A passphrase from somewhere else, such as a secret manager: call the helper in `configureTLS`, and do not use `--tls-certificate` and `--tls-key`.

### Docs

Server configuration page, client page, and a FAQ entry for #1379.

## Decisions (Fred, 2026-12-13)

* **Q1**: the helper and the flag.
* **Q2**: modern schemes only. Older ones may come later, if users ask for them.

* **No dependency** (Fred, 2026-12-13): our own decryption, in the runtime's `internal/pkcs8`, to delete if golang/go#8860 lands.
  `golang.org/x/crypto` does not read encrypted PKCS#8. `youmark/pkcs8` has no SHA-384/512, accepts 3DES and SHA-1, and panics on a
  damaged key. `go.step.sm/crypto/pemutil` adds three modules for every user of the runtime.

## Trajectory

1. ✅ Review this design
2. ✅ Runtime: helper, client option, tests with keys from OpenSSL [🏁]. Merged as runtime#583 (`8b4ba85`)
3. ✅ Generator: flag, fixtures for the three flag strategies [🏁] (`84705904b`)
   * ✅ D23, found on the way: `pflag` and `flag` servers ignored their flags (`aace69efe`)
4. ✅ Docs [📚]

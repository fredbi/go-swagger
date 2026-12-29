> [!NOTE]
> **Archived 2026-12-13** — done: the harness runs in CI since `b9808478d`. Left: deeper shutdown tests, now in the parked list of the release plan.

# Generated-server runtime harness + fixture shell cleanup

**Status:** 🚧 In progress — harness landed locally; CI wiring is the open follow-up
**Branch:** `remove-shells` (worktree `.worktrees/remove-shells`)
**Author:** Fred + Claude
**Last updated:** 2026-06-11

Status legend: ✅ done · 🚧 in progress · ⬜ todo · 💭 open question · ⏭️ deferred

---

## Outcome so far

Tidied up the historical `gen-fixtures.sh` family under `fixtures/` and replaced the one
genuinely-valuable script with a Go integration harness.

- ✅ Deleted **74** fixture shell scripts (`gen-fixtures.sh` / `build-script.sh` /
  `gen_templates.sh` / `exercise*.sh` / `killme.sh` / `go-test.sh` / `gen.sh`). None were
  referenced by CI, Makefiles, or any Go test — all superseded by
  `hack/codegen_nonreg_test.go` (the Go codegen non-reg harness driven by
  `codegen-fixtures.yaml`).
- ✅ Stripped the now-orphaned `!gen-fixtures.sh` negation line from **63** `.gitignore`
  files (kept the `gen-*` / `*.log` safety-net patterns).
- ✅ Added `hack/server_runtime_nonreg_test.go` — the Go replacement for
  `fixtures/bugs/1558/exercise.sh` (issue #1558 / #1473), plus the long-removed
  `hack/gen-self-signed-certs.sh` it depended on. Certs are minted in-process with
  `crypto/x509` (no openssl/bash).

### What the runtime harness asserts

Against a freshly generated #1558 TLS server (generate → `go mod init`/`tidy` → `go build`
→ run the binary), it covers behavior the codegen harness never touches:

- ✅ nominal: starts serving over TLS (mutual-TLS CA) and **shuts down gracefully** on
  SIGTERM (`Shutting down` / `Stopped serving`, exit 0)
- ✅ startup **aborts** (non-zero exit, never serves) for each broken TLS config: missing
  cert flag, missing key flag, nonexistent cert, corrupted cert, unusable key, nonexistent
  CA, corrupted CA

Run pattern mirrors `codegen_nonreg_test.go` (`//go:build ignore`, `package main`, invoked
explicitly with a `swagger` binary on PATH):

```sh
go install ./cmd/swagger
go test -v -timeout 10m hack/server_runtime_nonreg_test.go
```

No server bug found while building it; the single bug hit was in the harness itself
(Go left-to-right arg evaluation snapshotting output before `cmd.Wait()` — fixed).

---

## Follow-up: run the runtime harness from CI ⬜

**Goal:** exercise the generated-server runtime (TLS bootstrap + graceful shutdown) in CI,
on one of the generated servers — currently it only runs when invoked by hand.

- ⬜ Wire `hack/server_runtime_nonreg_test.go` into `.github/workflows/test.yaml`. Natural
  home is the existing **codegen integration job** (`needs.code-changed`-gated), which
  already installs the coverage-instrumented `swagger` binary
  (`go install ... ./cmd/swagger`) and sets `GOCOVERDIR`. Add a step:
  `go test -v -timeout 10m hack/server_runtime_nonreg_test.go`.
- ⬜ Keep it **ubuntu-only** — the harness sends SIGTERM and `t.Skip`s on Windows. The
  codegen job already runs `os: [ubuntu-latest]`, so it fits without matrix changes.
- ⬜ Decide whether to fold its coverage into the existing
  `go tool covdata textfmt` artifact step (the binary is already cover-instrumented).
- 💭 Run it against the #1558 server (as today) or repoint at a "richer" generated server
  (e.g. a canary fixture) so the TLS/shutdown path is exercised on real-world generated
  code rather than the minimal todo-list spec.

---

## Deferred: deeper shutdown coverage ⏭️

The harness only covers the *easy* shutdown path (single signal, idle server, TLS only).
The historically painful cases are **not** guarded yet — candidates if shutdown handling
regresses again:

- ⏭️ **Graceful-timeout expiry with an in-flight/hung connection.** `handleShutdown` does
  `server.Shutdown(ctx)` with `GracefulTimeout` but never falls back to `server.Close()`;
  a connection that won't drain can make `Serve()` never return → `wg.Wait()` hangs past
  the timeout. Test: hold an open request, SIGTERM, assert exit within `GracefulTimeout + ε`.
- ⏭️ **Second signal while shutting down.** `handleInterrupt` logs `Server already shutting
  down` and `continue`s — it does **not** force-exit. 💭 Confirm that's intended (most CLIs
  hard-kill on a second Ctrl-C).
- ⏭️ unix-socket shutdown path (socket file cleanup) and the plain-http (non-TLS) path.

> [!NOTE]
> Last revision: 2026-12-22 (implemented)

# self-update

## Summary

Add `swagger version --check`, which reports whether a newer release exists, and `swagger self-update`, which replaces
the running binary with a release binary from GitHub. Closes #124 (opened 2015).

The code lives in `cmd/swagger/internal/selfupdate`. It uses the standard library and `golang.org/x/mod/semver`, which
is already a direct dependency. No new module. The download is checked by SHA-256 against
`go-swagger-checksums.txt`. GPG signatures are left for later.

Target: v0.39.0, on `release-v039`.

## Context

The release already publishes everything we need (checked on v0.38.0):

- raw binaries `swagger_{os}_{arch}`, `.exe` on Windows, from the `release-single-binary` archive in
  `.goreleaser.yaml`. No archive to extract.
- `go-swagger-checksums.txt` (sha256sum format), plus a `.sig` for every asset.
- `commands.Version` stamped by ldflags with the tag (`v0.38.0`), in goreleaser and in the Dockerfile.

GitHub URLs, no API call, so no rate limit of 60 requests per hour and no JSON:

- `https://github.com/go-swagger/go-swagger/releases/latest` redirects to `.../releases/tag/{tag}`. Read the
  `Location` header, don't follow it.
- `https://github.com/go-swagger/go-swagger/releases/download/{tag}/{asset}`.

Libraries rejected:

- `rhysd/go-github-selfupdate` and its base `inconshreveable/go-update`: unmaintained for years.
- `creativeprojects/go-selfupdate`: pulls `go-github`, archive formats, several providers.
- `minio/selfupdate`: covers only the binary swap (about 40 lines here) and pulls `aead.dev/minisign`.

How swagger gets installed, and what self-update does with it:

| Install | How we tell | self-update |
|---|---|---|
| release binary | `Version` set, path not package-managed | replaces the binary |
| `go install` | `Version` empty, `debug.ReadBuildInfo` has a module version | refuses, prints `go install ...@latest` |
| local build | `Version` empty, `(devel)` | refuses |
| deb / rpm / apk | path is `/usr/bin/swagger` (nfpm `bindir`) | refuses, prints the package manager hint |
| Docker image | also `/usr/bin/swagger` | refuses (same check) |
| Homebrew | resolved path contains `/Cellar/` | refuses, prints `brew upgrade go-swagger` |

`version --check` works for every install: it only compares versions. With no stamped version, it compares the
module version from `debug.ReadBuildInfo`, or says it cannot tell for `(devel)`.

## Trajectory

1. 📝 `cmd/swagger/internal/selfupdate` package
   * 📝 `Latest(ctx)`: read the tag from the `/releases/latest` redirect
   * 📝 `Compare`: `semver.Compare` on the running version and the tag; reject a non-semver tag
   * 📝 `AssetName(goos, goarch)`: `swagger_{os}_{arch}[.exe]`, one place that mirrors the goreleaser template
   * 📝 download the asset and `go-swagger-checksums.txt`; check the SHA-256; size cap on both downloads
   * 📝 `Replace(exe, newBinary)`: write to a temp file in the executable's directory, `chmod` like the old binary, swap
     * Unix: `os.Rename` over the running binary
     * Windows: rename the running `.exe` to `.old`, move the new one in, rename back on failure; remove a stale `.old`
       on the next run
   * 📝 `Installed()`: classify the install as in the table above
   * 📝 base URL and HTTP client as options, for tests
2. 📝 Commands
   * 📝 `swagger version --check`: prints "up to date" or the newer version and how to get it; exit code 0 either way
   * 📝 `swagger self-update [--version vX.Y.Z] [--dry-run] [--force]`
     * `--version` installs a given release, older ones too (downgrade)
     * `--dry-run` downloads and checks, does not replace
     * `--force` skips the install-kind refusal (e.g. a release binary copied into `/usr/bin` by hand)
   * 📝 no background check, ever: no network call unless asked
3. 🏁 Tests
   * 📝 `httptest` server playing GitHub: redirect, assets, checksums
   * 📝 bad checksum, missing asset, missing entry in the checksums file, non-semver tag, redirect missing
   * 📝 `Replace` on a temp dir: content, mode, the old binary kept on failure
   * 📝 Windows swap path covered by the Windows CI runner. The test binary is a running `.exe`: rename
     `os.Executable()` to `.old`, write a file under the original name, restore both. Proves Windows allows the rename
     of a running image (overwrite and delete are refused, rename on the same volume is allowed)
   * 📝 one short retry on the second rename (antivirus may hold a fresh file for a moment)
   * 📝 `.old` cannot be deleted while the old process runs: the next run removes it; no delete-on-reboot (needs admin)
   * 📝 `Installed()` table test with injected path and version
4. 📚 Docs
   * 📝 regenerate usage docs (`swagger doc -d . -w 173 -i`), short `self-update_include.md`
   * 📝 installation page: mention `self-update` for release binaries
   * 📝 v0.39 migration notes: new commands
5. 🛠️ Release contract
   * 📝 comment in `.goreleaser.yaml` next to `release-single-binary`: self-update depends on this name
   * 📝 `AssetName` test pins the names against the goreleaser build matrix

## Actions

1. 📝 Write the package and its tests
2. 📝 Wire the commands
3. 📝 Docs and usage regeneration
4. 📝 Manual check against the real v0.38.0 release: `version --check` from a stamped v0.37.0-like build; `self-update
   --dry-run`; a real swap on a throwaway copy of the binary

Open points:

- 🔍 Which install command to print for `go install`: `github.com/go-swagger/go-swagger/cmd/swagger@latest`.
- 🔍 Homebrew: the formula name in homebrew-core (`go-swagger`) — check before printing it.

Later (not in this plan):

- ♥️ Verify `go-swagger-checksums.txt.sig` against an embedded public key. Needs `ProtonMail/go-crypto`
  (`x/crypto/openpgp` is frozen). A key rotation then needs a release that carries both keys.

## Achievements

2026-12-22, uncommitted on `release-v039`:

1. ✅ `cmd/swagger/internal/selfupdate`: `Latest`, `Download` (SHA-256), `AssetName`, `Canonical`/`Newer` (git describe
   suffix dropped), `Replace` (move-aside on Windows, one retry), `RemoveOld`, `Classify` ⭐⭐
2. ✅ `swagger version --check`, `swagger self-update [--version] [--dry-run] [--force]`
3. ✅ tests: fake GitHub server, checksums, `Replace` both paths on any OS, running test binary renamed (the Windows proof
   runs on the Windows CI runner), `Classify` table, `AssetName` pinned to `.goreleaser.yaml`; two sabotages caught
4. ✅ docs: usage pages regenerated, `self-update_include.md`, `version_include.md`, install-binary "Update", v0.39 notes
5. ✅ manual run against github.com: v0.37.0-stamped build → `--check`, `--dry-run`, real swap; sha256 matches v0.38.0

Review (2026-12-22): `Classify` looks at the path only. `go install` and builds from source are the main users of
self-update, so they pass; only `/usr/bin/swagger` and Homebrew are refused without `--force`. A local build gets a
git pseudo-version (Go 1.24+), newer than the release it started from, so it compares correctly.

Open points settled: Homebrew has no formula (homebrew-core 404, install docs say the tap is broken), so the hint is
generic; the `go install` hint is `GoInstallCommand`.

## Appendix: risks

- The redirect trick depends on github.com behaviour, not on a documented API. If it breaks, fall back to
  `api.github.com/repos/go-swagger/go-swagger/releases/latest` (`tag_name`), with the rate limit.
- SHA-256 from the same release protects against a corrupted or truncated download, not against a tampered release.
  Say so in the docs.
- Replacing a binary the user cannot write (`/usr/local/bin` without root): fail with the permission error and the
  path, no `sudo` dance.

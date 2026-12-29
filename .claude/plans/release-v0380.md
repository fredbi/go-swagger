> [!NOTE]
> Last revision: 2026-12-22 — v0.38.0 released (2026-12-20), examples `markdown-site` and `prewired-auth` merged and published.
> 2026-12-19 — rebased on master (#3593).
> 2026-12-15 — rebased on master (#3596), Docker Hub push committed, `genapp` moved to v0.39.0.
> 2026-12-14 — bumps squashed, CI green, scope of the last week decided with Fred. Finished work is in
> [archives/release-v0380-done.md](archives/release-v0380-done.md) (the full plan as it was, with the commit table and the decisions).

# Release v0.38.0

## Summary

v0.38.0 follows v0.37.0 (tagged at `0a9fe66c1`, the base of our branch). It is the last v0.x release with a broad scope. In 2027 the only
objective is the new spec and analyzer models in go-openapi/core, for the `v2` issues and OpenAPI 3.x.

Done: auth, packaging, install docs, triage, crash and no-compile defects, server initialization, markdown anchors, codegen diagnostics.
Released on 2026-12-20, after the merge of #3597. The examples are merged and published. The renderer on `genapp` moved to v0.39.0.

## Context

* Branch `release-v038`, worktree `.worktrees/release-v038`, rebased on master `61df33f3a` (#3593) on 2026-12-19: 78 commits,
  tip `5e982233b` (usage pages regenerated), pushed to the fork. Older hashes: `backup/release-v038-before-rebase-3593`. Merged directly, no PRs.
* Pushed to the fork on 2026-12-14 (`177fe65b5`). CI runs on draft PR #3597. Fred merges later.
* The bumps were squashed on 2026-12-14: hashes after `7a7595c49` changed. Older hashes in these plans are on
  `backup/release-v038-before-squash`.
* ✅ Examples `master` (Fred, 2026-12-16, not pushed): dependencies, the three fixes for "Regen examples", a regeneration with
  v0.37 and one with v0.38 (`b6a9347`), then my `230fd3a` (six `lines` ranges). A regeneration with the `release-v038` tip gives
  no diff. ✅ `97af5c4` requires `go-openapi/analysis` directly (`go mod tidy`)
* 📝 Examples, after #3597: regenerate again for #3601 and #3593 (7 files: `cli/`, `stratoscale/models/order.go`), make
  `go-openapi/go-yaml` a direct dependency, move the range of `cli/cli/cli.go` in `cli-client.md` from 210-241 to 236-267
* ⏳ CI on `5e982233b` (2026-12-19): running. Before the rebase, on `f704e6800` (2026-12-16): 36 pass, 4 skipped, none failing. "Regen examples" green after the examples fixes.
* go.mod pins released versions only: runtime v0.34.0, codescan v0.36.10.
* codegen is pinned at v0.0.11.

| Plan | Holds |
|---|---|
| [markdown-site.md](markdown-site.md) | design of `generate markdown site` |
| [genapp-renderer.md](genapp-renderer.md) | gaps of `genapp` against the renderer; `go mod tidy` |
| [migrate-v0.38.md](migrate-v0.38.md) | facts behind the pages `migrate/v0.38/` of the doc site |
| [go-swagger-defects.md](go-swagger-defects.md) | parked and v2 defects |
| [issue-triage-v2.md](issue-triage-v2.md) | buckets v0.39.0, `v2`, `future/maybe`; draft comments |
| [cli-polymorphism.md](cli-polymorphism.md) | parked: `generate cli` rethink |
| [codegen-quirks.md](codegen-quirks.md) | v2 acceptance criteria |

## Trajectory

Numbers are those of the original plan.

1. ✅ Auth. 1.6, the authorization code flow, is an example for after v0.38.0
2. Packaging [🛠️]: ✅ arm64, apk, valid signatures. ✅ 2.4 Docker Hub
3. ✅ Install docs
4. ✅ Issues: the 22 issues of the milestone are fixed on the branch
5. ⛔ Renderer on `genapp` [🧪]: v0.39.0
6. ✅ Server initialization defects
7. Markdown: ✅ anchors. 🔍 7.2 Hugo-compatible output
8. ✅ Codegen diagnostics, round 1
9. ⛔ Playground: remote `$ref` and spec actions. They go to a separate plan
10. 📝 Release prep

## Actions

### To do before the release

1. ✅ **Docker Hub** [🛠️] (2.4). Image `goopenapi/go-swagger` (organization ID `goopenapi`, name "go-openapi")
   1. ✅ Secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (a personal access token), set by Fred (2026-12-15)
   2. ✅ `build-docker.yml` pushes on every merge to master and every release, all tags but `sha-*` (a second
      `metadata-action` call). README badge, install pages. Committed `49ae3f49a` (2026-12-15)
   3. 📝 First real check: the merge of #3597. CI on the PR does not log in
   4. ♥️ README sync to Docker Hub (`peter-evans/dockerhub-description`): not done, the token would need delete scope
2. ⛔ **Renderer on `genapp`**: moved to v0.39.0 (Fred, 2026-12-15), with `--tidy`.
   Gap list: [genapp-renderer.md](genapp-renderer.md), plan: [release-v0390.md](release-v0390.md)
3. ✅ **Multi-page markdown for Hugo** [📚] (7.2)
   1. ⏳ Design: [markdown-site.md](markdown-site.md), `generate markdown site`, accepted by Fred (2026-12-14)
   2. ✅ Render several pages: written and tested, committed `0749e4a6f` (2026-12-14)
   3. ✅ Example with custom templates: merged, examples#171 (2026-12-20)
4. ✅ **Examples**, merged on 2026-12-20: `markdown-site` (examples#171), `prewired-auth` (examples#172, follow-up examples#173).
   [Page of `prewired-auth`](https://goswagger.io/examples/guides/authentication/prewired-auth/) online, CI green on `master` (2026-12-22)
5. 📝 **Migration guide** [📚]: written (`cd0acd28e`). Check it on the regenerated examples
6. 🔍 Small checks: the playground diagnostics panel in a browser; the Markdown links on a file rendered by GitHub. Fred tests by hand this week

### Release steps, in order

1. ✅ codescan v0.36.10 released (2026-12-13) and pinned
2. ✅ Bumps squashed, one commit per library: strfmt v0.28.0 (#1863), runtime v0.34.0 (#1787, #2647, #2670), codescan v0.36.10.
   analysis v1.0.3 (#1858) is in the repeated-key fix `033597cca`, because loads v0.26.0 requires it
3. ✅ Regenerate the examples, then check the `lines` ranges of their doc site: 6 of 18 moved, fixed in `230fd3a` (2026-12-16)
4. 📝 Push the branch to the fork, CI green on PR #3597, then Fred merges it into `master` with a merge commit (no squash, no rebase: the 78 commits stay auditable)
5. 📝 Release notes: the guide, plus the signatures paragraph (below)
6. 📝 After the merge: check that the issues of the milestone closed. Only #1921 has no closing line: close it by hand, with Fred's approval
7. 🔍 After the first apk push: file name `swagger-*.apk`, and the `#formats-alpine` link of the install page
8. 📝 Housekeeping: `fix/2469-windows-refs` and its worktree, the 2019 branch `fix-1863`. `fix/yaml-parser` still points to the old history:
   the other session resets it

### Fred, this week

* 📝 **Signatures and passphrase.** The `.sig` files of v0.33.2–v0.36.8 sign the GPG passphrase, not the files
  1. 🚨 Fred rotates the passphrase: the asset DSA key, `GPG_NFPM_KEY`, `CI_BOT_GPG_PASSPHRASE`
  2. 📝 Then delete the old `.sig` assets from the 16 releases. Public action: ask first
  3. 📝 Release notes: these signatures never covered their files and were removed; v0.38.0 has valid ones. No CVE
  4. 🔍 Optional: move the asset key from DSA to RSA or Ed25519

### On hold until Fred says so

* ⏸️ Comments on the `v2` and `future/maybe` issues, drafts in [issue-triage-v2.md](issue-triage-v2.md)

### Parked

* ⏸️ Defects D14, D19, D20, D22: [go-swagger-defects.md](go-swagger-defects.md)
* ⏸️ `generate cli` rethink, with `--client-id` / `--client-secret`: [cli-polymorphism.md](cli-polymorphism.md)
* ⏸️ #1464 for JSON: a JSON spec with a repeated key still passes `validate`. Only YAML is covered
* ♥️ Diagnostics: more decision hints; the other commands (validate, diff, flatten…); `DumpData` still prints to stdout
* 📝 `verify` and `verify server` (v0.37.0, #3537) have no page in `usage/`; the other usage pages drift from `swagger doc` (weights, flag order)
* ♥️ Doc guardrails [🛠️]: fail the build on dead links, diff the generated `usage/` pages in CI, check that each flag and extension is documented
* 📝 Sibling doc sites: mount pattern `'**.go'` instead of `'**/*.go'`; dead anchor `ContextValidatable` and 4 broken pages on the examples site
* ♥️ Naming: variadic `camelize .Name "Field"`; codegen `IdentUnexported` is not idempotent on `IDI`-like runs
* ♥️ Runtime harness [🏁]: shutdown with a hung connection, second signal, unix socket, plain http
* ⏸️ Alpine aports `testing`

### After v0.38.0

1. ✅ Example `prewired-auth`: merged and published (examples#172, examples#173, 2026-12-20)
2. 📝 Runtime: more checkers for `--with-auth`, next to `StaticKeys`. Notes: last appendix of [server-auth.md](archives/server-auth.md)
   1. 📝 Token introspection (RFC 7662), in `runtime/security`, standard library only
   2. 📝 JWT check with the issuer's public keys, in a separate runtime module
3. 📝 Login flow: refresh `go-swagger/examples/oauth2`, an example, no runtime code [📚]
   * Generate it with `--with-auth`, and use the JWT or introspection checker once it exists
   * ❌ `implementation.go` uses one fixed `state` for all logins: make it random, one per login
   * ❌ it logs the authorization code and the raw token: remove
   * ❌ it accepts a token issued to another application: check the audience
   * Update the runtime page that mirrors it, `docs/doc-site/usage/examples/auth/oauth2-access-code.md`
4. 📝 v0.39.0: [release-v0390.md](release-v0390.md); issue candidates in [issue-triage-v2.md](issue-triage-v2.md),
   reviewed in January 2027
5. ♥️ Registry cleanup [🛠️]: `clean-docker.yml` prunes ghcr.io only, through the GitHub API; quay.io and Docker Hub keep
   every tag. Fred's idea (2026-12-15): one job for all registries with a tool like `regctl`, wrapped as an action. Not now.
   Docker Hub documents no API call to delete a tag (the web UI can)

## Achievements

Details, commits and decisions: [archives/release-v0380-done.md](archives/release-v0380-done.md).

* ✅ #3275: `generate spec --infer-required` and `--validation-tags` (`6e9f4be5d`). Loading options (`GOOS`, `GOFLAGS`…) have no flag, on purpose
* ✅ CI [🛠️]: both codegen fixture files run, Windows defects of `serve --watch` and of completion fixed
* ✅ Auth ⭐⭐⭐: [server](archives/server-auth.md) (#2070, #2647), [client](archives/client-auth.md) (#2891), [cookies](archives/cookie-auth.md) (#3111),
  [client certificates](archives/client-cert-auth.md) (#2877), [encrypted TLS keys](archives/tls-key-passphrase.md) (#1379)
* ✅ [`strfmt.Binary`](archives/binary-format.md) (#1863) and the [embedded spec](archives/embedded-spec.md) (D6) ⭐⭐
* ✅ [Codegen diagnostics](archives/codegen-diagnostics.md) ⭐⭐
* ✅ [Markdown anchors](archives/markdown-anchors.md) (#2612)
* ✅ [YAML](archives/yaml-duplicate-keys.md): repeated keys rejected, merge keys accepted, valid YAML written (#1464, #1193)
* ✅ Issues #477, #1787, #1858, #2132, #2304, #2446, #2469, #2635, #2670, #2797; defects D4–D6, D10, D13, D16, D17, D21, D23, D24
* ✅ runtime v0.34.0 released

## Won't do

* ⛔ Playground: remote `$ref`, flatten, expand, mixin. Fred wants another plan to improve the playground further. Starting point:
  [Trajectory 6](archives/codegen-playground.md)
* ⛔ Any change to `generate cli` in v0.38.0: [cli-polymorphism.md](cli-polymorphism.md)
* ⛔ Re-sign the old releases: nothing trusted ties today's files to the published ones
* ⛔ #2309, `Validate` on server params, and two distinct routes `/a` and `/a/`: v2
* ⛔ #1687, order of schemes in an AND: v2
* ⛔ Late binding of handlers in `AddMiddlewareFor`: docs only

## Appendix: out of this release, Hugo upgrade

📝 **Hugo upgrade of all doc sites** [🛠️], go-swagger and the others. Separate topic, outside the release flow (Fred, 2026-12-14).

For go-swagger: CI pins Hugo v0.153.3 and relearn 9.0.3 in `update-doc.yml`. Tested with v0.172.3 (2026-12-14):

* relearn 9.0.3 fails (`.Site.Sites`, `.Site.Languages` removed). relearn 9.6.0 works: both move together
* `hack/doc-site/hugo/layouts/partials/redirects.html:10`: `site.Data` was removed, use `hugo.Data`
* `hugo.yaml`: `languageCode` becomes `locale`, `externalLinkTarget` becomes `link.externalTarget` (warnings)
* relearn 9.6.0 deprecates the shortcodes `notice` (`callout`) and `children` (`pages`): about 40 warnings, not errors

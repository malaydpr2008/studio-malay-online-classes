# ADR-0003 · Local Zero-Minute CI via Multi-Repo `hc-gate` (`just gate`)

- **Status:** Accepted; amended 2026-11-21 (PR checks on the first PC, see the end)
- **Date:** 2026-11-20

## Context
GitHub Actions cloud minutes are exhausted, the Windows dev PC (`dev-pc`) is busy with heavy workloads, and `home-cloud` D14 prohibits registering a GitHub Actions runner daemon directly on the production server. Meanwhile, `home-cloud` already operates a battle-tested isolated throwaway VM gate (`hc-gate` + `ci-base` + `br-ci` firewall + single-run lock).

## Decision
Use **`just gate` executed inside throwaway `ci-base` Incus VMs via an extended multi-repo `hc-gate`** as the single CI and deploy gate for `studio-malay-online-classes` (0 GitHub Actions minutes). Share `/run/home-cloud-gate.lock` and lowest CPU/disk priority with `malay-online-classes` so live production never degrades. Post commit status (`ci/local-gate`) to GitHub PRs via `gh`.

## Consequences
- **Positive:** Zero GitHub Actions minutes forever, scales to unlimited repos without needing a GitHub Organization, eliminates maintaining duplicate `ci.yml` + `steps.sh` pipelines, preserves D14, and guarantees full VM isolation on `br-ci`.
- **Trade-off:** Full CI logs are stored locally under `/srv/hdd/ci/runs/` rather than streaming in the GitHub Actions UI; PR comments/status checks still summarize pass/fail clearly on GitHub.

## Amendment (2026-11-21, `home-cloud` D20)
The server runs low on memory, so the owner split the work:
- **PR checks run on the first PC's self-hosted runner `dev-pc`** (Windows PC, WSL `moc-ci`, Docker), like the app's. A `.github/workflows/ci.yml` with one job runs `just gate` on each PR, so `just gate` stays the single CI definition. Self-hosted runners use no billed GitHub minutes. The owner registers a runner for this repo at the first PC's keyboard (`home-cloud` R23).
- **The server's `hc-gate` stays the only go-live check.** It tests each new `main` commit in a throwaway `ci-base` VM before deploy, as above, but no PR branches and no `ci/local-gate` PR status. The first PC is untrusted (`home-cloud` D16): its results never decide a deploy (D17).
- The first PC only runs tests: no secrets, no SSH to the server, no development there. Development happens on the server in the memory-limited dev VM (`home-cloud` S22).

## Amendment 2 (2026-11-22, Slice 000 as built)
- `hc-gate` is multi-repo (`home-cloud` R24, owner-authorised): `repos.json` with `app` (deployed) and `studio` (tested only until Slice 012), one shared lock and VM image, at most one VM run per poll with the website first, Studio errors and memory waits never alert about the website.
- `just gate` clones `HEAD` to local disk and runs its checks inside throwaway containers that join the gate's own Compose networks (no published database ports), so it behaves the same in the dev VM (rootless Docker), on `dev-pc` and in the `hc-gate` VM, and never collides with the main site's gate.
- The PR workflow refuses fork PRs (the runner is the owner's PC).


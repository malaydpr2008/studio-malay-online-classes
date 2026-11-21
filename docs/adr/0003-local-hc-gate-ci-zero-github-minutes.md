# ADR-0003 · Local Zero-Minute CI via Multi-Repo `hc-gate` (`just gate`)

- **Status:** Accepted
- **Date:** 2026-11-20

## Context
GitHub Actions cloud minutes are exhausted, the Windows dev PC (`dev-pc`) is busy with heavy workloads, and `home-cloud` D14 prohibits registering a GitHub Actions runner daemon directly on the production server. Meanwhile, `home-cloud` already operates a battle-tested isolated throwaway VM gate (`hc-gate` + `ci-base` + `br-ci` firewall + single-run lock).

## Decision
Use **`just gate` executed inside throwaway `ci-base` Incus VMs via an extended multi-repo `hc-gate`** as the single CI and deploy gate for `studio-malay-online-classes` (0 GitHub Actions minutes). Share `/run/home-cloud-gate.lock` and lowest CPU/disk priority with `malay-online-classes` so live production never degrades. Post commit status (`ci/local-gate`) to GitHub PRs via `gh`.

## Consequences
- **Positive:** Zero GitHub Actions minutes forever, scales to unlimited repos without needing a GitHub Organization, eliminates maintaining duplicate `ci.yml` + `steps.sh` pipelines, preserves D14, and guarantees full VM isolation on `br-ci`.
- **Trade-off:** Full CI logs are stored locally under `/srv/hdd/ci/runs/` rather than streaming in the GitHub Actions UI; PR comments/status checks still summarize pass/fail clearly on GitHub.

# Story Studio (`studio.malayonlineclasses.in`)

Private, self-hosted studio for whole story universes: novels and short stories with a deep Story Bible, media
galleries and maps, a timeline that tracks where everyone is and what they know, and later automatic comics and
films. Planning is complete; it is built slice by slice (`docs/08-slice-roadmap.md`).

**Implementing anything? Start at [`docs/guides/00-start-here.md`](docs/guides/00-start-here.md).**

## Daily workflow (on the home server)

Nothing is installed on the server itself: every tool runs in the memory-limited dev VM (`home-cloud` S22).

```bash
sudo hc-dev start                                                   # ~10 s
sudo hc-dev exec studio-malay-online-classes -- just dev-up         # first build ~10 min, then < 2 min
sudo hc-dev status                                                  # the VM address, e.g. 10.30.0.2
```

Open `http://<vm-address>:8180/` (studio) and `http://<vm-address>:8180/api/v1/health/` (API).

| Task | Command (prefix every line with `sudo hc-dev exec studio-malay-online-classes --`) |
|---|---|
| API tests / lint | `just api-test`, `just api-lint`, `just migrations-check` |
| Web tests / lint | `just web-test`, `just web-lint`, `just web-e2e` |
| API schema → typed client | `just gen-client` |
| Everything, like CI | `just gate` (tests the **committed** HEAD) |
| All recipes | `just` |

- Edit files on the server as usual; the VM sees them at once. **Commit and push on the server**, not in the VM
  (the VM can't write `.git`).
- When you are done: `sudo hc-dev stop` (gives its memory back to the website).

## Checks

- **PR checks:** `.github/workflows/ci.yml` runs `just gate` on the first PC's runner `dev-pc` (0 billed minutes).
  One-time setup by the owner: `specs/000-foundation/quickstart.md` §4.
- **Go-live check:** the server's `hc-gate` runs `just gate` on every new `main` commit in a throwaway VM. Only it
  decides what goes live.

## Layout

`apps/api` (Django + DRF) · `apps/web` (Next.js) · `packages/api-client` (generated, never hand-edited) ·
`infra/docker` (compose files, Caddy, gate toolbox) · `scripts/gate` (`just gate`) · `docs/` · `specs/`.

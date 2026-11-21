# Contract: multi-repo `hc-gate` (home-cloud change, owner-authorised in Slice 000)

## Behaviour that MUST stay identical for the main site (`app`)
- `sudo hc-gate poll|run|status|clean` without `--repo` act on `app` exactly as before.
- Files: `/var/lib/home-cloud/gate/app.git`, `/var/lib/home-cloud/gate/state.json`, `/var/lib/home-cloud/deployable` (read by S11 deploy) — same paths, same formats.
- Run folders `/srv/hdd/ci/runs/<utc>-<sha12>` for app keep their form.

## New for Story Studio (`studio`)
| Item | Value |
|---|---|
| Repo config | `/usr/local/lib/home-cloud/gate/repos.json` (from `infra/gate/repos.json`) |
| Deploy key | `/etc/home-cloud/gate-deploy-key-studio` (+ `.pub`), read-only deploy key on `malaydpr2008/studio-malay-online-classes`, created by `apply.sh` if missing, never overwritten |
| Mirror | `/var/lib/home-cloud/gate/studio.git` |
| State | `/var/lib/home-cloud/gate/state-studio.json` |
| Deployable | `/var/lib/home-cloud/studio-deployable` (written on PASS; **not read by anything until Slice 012**) |
| Run folders | `/srv/hdd/ci/runs/<utc>-studio-<sha12>` |
| `gate.log` | each entry gains `"repo": "app" | "studio"` (old entries without it = app) |
| Lock, VM image, firewall, memory wait, limits | shared / identical |
| Commands | `hc-gate run --repo studio [--commit SHA] [--retry] [--trial-failing]`, `hc-gate status` lists both repos, `poll` tests app first then studio |

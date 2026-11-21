# Quickstart: Slice 000 (daily workflow)

## 1. Start developing (server keyboard or an agent on the server)
```bash
sudo hc-dev start
sudo hc-dev exec studio-malay-online-classes -- just dev-up      # first time ~10 min, later < 2 min
sudo hc-dev status                                              # shows the VM address, e.g. 10.30.0.x
```
Open `http://<vm-address>:8180/` (web), `http://<vm-address>:8180/api/v1/health/` (API), `http://<vm-address>:8125/` (Mailpit).

## 2. Everyday commands (inside the VM)
```bash
sudo hc-dev exec studio-malay-online-classes -- just api-test
sudo hc-dev exec studio-malay-online-classes -- just web-test
sudo hc-dev exec studio-malay-online-classes -- just gen-client   # also exports the schema
```
Edit files on the host as usual; the VM sees changes. **Commit and push on the host** (the VM can't write `.git`).

## 3. Before a PR
```bash
git commit …                                                     # the gate tests the committed HEAD only
sudo hc-dev exec studio-malay-online-classes -- just gate
```
When done: `sudo hc-dev stop` (gives memory back to the website).

## 4. PR checks on the first PC (owner, once, at the first PC's keyboard)
GitHub → `studio-malay-online-classes` → Settings → Actions → Runners → New self-hosted runner (Linux x64). Install it in the same WSL distro used for the main site's runner, in a separate folder (e.g. `~/actions-runner-studio`), with labels `dev-pc` (plus the default `self-hosted, linux, x64`), and run it as a service. No secrets are needed.
Also: Settings → Actions → General → *Fork pull request workflows from outside collaborators* → **Require approval for all outside collaborators** (the workflow itself also refuses fork PRs).

## 5. Go-live gate on the server
`sudo hc-gate status` shows both repos; `sudo hc-gate run --repo studio` tests Story Studio's newest `main` now.

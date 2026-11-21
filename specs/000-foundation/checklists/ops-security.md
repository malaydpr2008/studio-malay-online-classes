# Ops & Security Checklist: Foundation & Local CI Gate

**Purpose**: Requirements-quality check for CI, secrets, isolation and server-safety requirements before tasks.
**Created**: 2026-11-22 · **Feature**: [spec.md](../spec.md)

## CI integrity
- [x] CHK001 Is the gate's tested commit unambiguous (HEAD only, SHA printed)? [Spec US2-3, FR-011]
- [x] CHK002 Are exit codes defined for pass / test failure / setup error? [FR-011]
- [x] CHK003 Is cleanup required on pass, fail and interruption? [US2-4, SC-004]
- [x] CHK004 Are the gate steps listed exactly and traceable to `docs/09-ops.md` §3.B? [FR-011, research R3]
- [x] CHK005 Is collision with the sibling gate on the same machine addressed? [FR-012, R2]
- [x] CHK006 Is it stated that `dev-pc` results never decide a deploy? [US3, Constitution VIII]

## Secrets & trust
- [x] CHK007 Does the workflow require read-only permissions and no secrets? [FR-013, US3-3]
- [x] CHK008 Is `pull_request_target` excluded? [plan Security]
- [x] CHK009 Is the `hc-gate` deploy key for Studio separate, read-only, never overwritten? [contracts/hc-gate-repos.md]
- [x] CHK010 Are committed env files limited to examples without values? [contracts/env.md]
- [x] CHK011 Does the health endpoint avoid leaking exception text or internal versions? [FR-004, edge cases]

## Server safety
- [x] CHK012 Is "nothing installed on the host" a requirement with a stated workflow? [FR-016]
- [x] CHK013 Is the dev stack's memory bounded and measurable? [FR-017, SC-005]
- [x] CHK014 Is the main site's `hc-gate` behaviour required to stay identical, with a proof step? [FR-015, plan home-cloud Impact]
- [x] CHK015 Is Studio's `deployable` file explicitly inert until Slice 012? [contracts/hc-gate-repos.md]

## Production readiness of shared config
- [x] CHK016 Are CSP, nosniff, Referrer-Policy and body-size limits specified for `Caddyfile.prod`? [FR-010]
- [x] CHK017 Is `/internal-media/` required to be unreachable from outside? [FR-010, FR-014]
- [x] CHK018 Are unsafe prod settings required to be refused at start, with tests? [research R7]

All items pass; no gaps found.

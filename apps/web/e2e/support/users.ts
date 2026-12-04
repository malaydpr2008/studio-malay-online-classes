// Mirror of apps/api/core/management/commands/_e2e_users.py (seeded by `manage.py seed_e2e`,
// which `just web-e2e` and the gate run before Playwright). Test-only credentials.
export type E2EUser = {
  email: string;
  displayName: string;
  password: string;
  /** base32 TOTP secret; null = no authenticator (first-time setup test) */
  totpSecret: string | null;
};

export const OWNER: E2EUser = {
  email: "e2e-owner@studio.test",
  displayName: "E2E Owner",
  password: "Saffron-lantern-river-2741",
  totpSecret: "QSENM6HNV6QZKJPIUIYZHZPRG2TQKKJZ",
};

export const SECOND: E2EUser = {
  email: "e2e-second@studio.test",
  displayName: "E2E Second",
  password: "Monsoon-cedar-harbor-5836",
  totpSecret: "FIV4RIE5K6YWRNQ356AAOOMUQHR4DXXG",
};

export const FRESH: E2EUser = {
  email: "e2e-fresh@studio.test",
  displayName: "E2E Fresh",
  password: "Indigo-quarry-meadow-9127",
  totpSecret: null,
};

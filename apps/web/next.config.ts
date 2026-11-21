import type { NextConfig } from "next";

// In dev the browser reaches Next through Caddy at the dev VM's address (http://10.30.0.x:8180).
// Next blocks cross-origin access to its dev resources (HMR, chunks) unless the host is allowed here;
// `just dev-up` passes the VM's address in DEV_ORIGIN_HOSTS (comma-separated).
const devOrigins = [
  "localhost",
  "127.0.0.1",
  ...(process.env.DEV_ORIGIN_HOSTS ?? "")
    .split(",")
    .map((h) => h.trim())
    .filter(Boolean),
];

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  reactStrictMode: true,
  allowedDevOrigins: devOrigins,
  // workspace package shipped as TypeScript source
  transpilePackages: ["@studio/api-client"],
  // Private studio: never indexed (docs/00-vision.md: no public storefront)
  async headers() {
    return [
      {
        source: "/((?!_next/).*)",
        headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
      },
    ];
  },
};

export default nextConfig;

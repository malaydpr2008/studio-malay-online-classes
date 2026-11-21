// Web liveness for hc-watch and the gate (home-cloud Contract "Health checks").
export const dynamic = "force-dynamic";

export function GET() {
  return Response.json({ status: "ok" });
}

import { redirect } from "next/navigation";

/** `/projects/[slug]/settings` opens General. */
export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  redirect(`/projects/${slug}/settings/general`);
}

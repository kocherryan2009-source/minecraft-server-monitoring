import type { Metadata } from "next";

import { AssetView } from "@/components/views/asset";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: decodeURIComponent((await params).id).split(":").at(-1) };
}

export default async function AssetPage({ params }: Props) {
  return <AssetView id={decodeURIComponent((await params).id)} />;
}

import Link from "next/link";

export default function NotFound() {
  return (
    <div className="py-16">
      <h1 className="text-lg font-semibold">Page not found</h1>
      <p className="text-ink-2 mt-1 mb-4">This address does not exist in MarketMind.</p>
      <Link href="/" className="button">
        Go to the overview
      </Link>
    </div>
  );
}

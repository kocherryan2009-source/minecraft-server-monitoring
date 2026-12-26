import type { NextConfig } from "next";

// The browser only talks to Next.js, which forwards /api to the Python backend.
const backendUrl = (process.env.BACKEND_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "same-origin" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  // Do not let Next.js write its own AGENTS.md into the project.
  agentRules: false,
  experimental: { agentUpgrade: false },
  turbopack: { root: import.meta.dirname },
  rewrites: async () => [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }],
  headers: async () => [{ source: "/:path*", headers: securityHeaders }],
};

export default nextConfig;

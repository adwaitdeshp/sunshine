import type { NextConfig } from "next";

// The browser only talks to Next; /api/* is proxied to the FastAPI backend,
// so no CORS setup is needed in development or behind one host in production.
const API_URL = process.env.SUNSHINE_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Self-contained server bundle for the Docker image (see /Dockerfile).
  output: "standalone",
  // Let phones and tablets on the home network use the dev server
  // (`pnpm dev -H 0.0.0.0`), e.g. http://192.168.1.20:3000.
  allowedDevOrigins: ["192.168.*.*", "10.*.*.*", "*.local"],
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;

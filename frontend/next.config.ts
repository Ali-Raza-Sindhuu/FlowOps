import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  devIndicators: false,
  async rewrites() {
    return [{
      source: "/api/:path*",
      destination: `${process.env.FLOWOPS_BACKEND_URL || "http://localhost:8000"}/api/:path*`,
    }];
  },
};

export default nextConfig;

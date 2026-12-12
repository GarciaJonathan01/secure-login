import type { NextConfig } from "next";

const backend = process.env.SECURE_LOGIN_BACKEND_URL || "http://127.0.0.1:3000";

const nextConfig: NextConfig = {
    reactStrictMode: true,
    async rewrites() {
        return [{ source: "/api/:path*", destination: backend + "/api/:path*" }];
    },
};

export default nextConfig;

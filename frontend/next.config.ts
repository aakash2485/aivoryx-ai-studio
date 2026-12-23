import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow production verification builds to use an output directory separate from `next dev`.
  distDir: process.env.NEXT_BUILD_DIR || ".next",
  reactStrictMode: true,
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "res.cloudinary.com" },
      { protocol: "https", hostname: "lh3.googleusercontent.com" },
    ],
  },
};

export default nextConfig;

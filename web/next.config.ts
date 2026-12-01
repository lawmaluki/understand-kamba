import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The site is fully client-side (API calls go from the browser), so ship it
  // as plain static files: no serverless functions, no ISR, no Fluid CPU.
  output: "export",
  images: { unoptimized: true },
};

export default nextConfig;

import type { NextConfig } from "next";

// Static export is opt-in via STATIC_EXPORT=1 (used only by the ZCode Sites deploy pipeline).
// Normal `next dev` / `next build` behavior is unchanged.
const staticExport = !!process.env.STATIC_EXPORT;

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: !staticExport,
  partialPrefetching: !staticExport,
  ...(staticExport ? { output: "export" as const } : {}),
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;

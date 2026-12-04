import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  // This app is a fully client-rendered dashboard wired to a REST API (auth
  // state in localStorage, every page's data is per-user and dynamic), so
  // static prerendering / PPR features don't apply and are left off.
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

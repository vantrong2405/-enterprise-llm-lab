// NEXT_DIST_DIR lets two copies run side by side (one per customer) without sharing the build folder.
// NEXT_OUTPUT=standalone builds a small self-contained server (see deploy/README.md): only Node is needed on the server.
export default {
  reactStrictMode: true,
  distDir: process.env.NEXT_DIST_DIR || ".next",
  ...(process.env.NEXT_OUTPUT === "standalone" ? { output: "standalone" } : {}),
};

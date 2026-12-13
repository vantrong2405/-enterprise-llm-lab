// NEXT_DIST_DIR lets two copies run side by side (one per customer) without sharing the build folder.
export default { reactStrictMode: true, distDir: process.env.NEXT_DIST_DIR || ".next" };

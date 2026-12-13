import type { CSSProperties } from "react";
import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "./providers";
import { loadBrand } from "@/lib/brand";
import { loadStore } from "@/lib/store";

export const dynamic = "force-dynamic"; // the brand comes from the customer folder chosen by DATA_DIR at start-up

export function generateMetadata(): Metadata {
  const b = loadBrand(loadStore().dir);
  return { title: `${b.short ? b.short + " · " : ""}Trợ lý hỏi đáp`, ...(b.mark ? { icons: { icon: "/api/brand/mark" } } : {}) };
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const b = loadBrand(loadStore().dir);
  const theme = { "--brand": b.color, "--brand-strong": b.colorStrong, "--header-bg": b.headerBg } as CSSProperties;
  return (
    <html lang="vi">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=Lora:wght@500;600;700&family=Lexend:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
      </head>
      <body style={theme} data-theme={b.theme}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}

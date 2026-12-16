import type { Metadata } from "next";
import "@fontsource/manrope/400.css";
import "./globals.css";
import { StoreProvider } from "@/components/store-provider";
import { THEME_BOOT } from "@/lib/theme-boot";

export const metadata: Metadata = {
  title: "FlowOps — Personal OS",
  description: "A focused space for the systems that move your life forward.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: THEME_BOOT }} /></head>
      <body><StoreProvider>{children}</StoreProvider></body>
    </html>
  );
}

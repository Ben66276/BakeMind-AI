import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BakeMind AI | 智能经营决策平台",
  description: "烘焙连锁企业智能经营决策助手",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
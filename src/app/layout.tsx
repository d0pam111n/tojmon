import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Tojmon",
  description: "Восстановление таджикской раскладки (ғ, ӣ, қ, ӯ, ҳ, ҷ)",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ru" className="h-full antialiased">
      <body className="min-h-full bg-white text-[#0a0a0a]">{children}</body>
    </html>
  );
}

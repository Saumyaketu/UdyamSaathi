import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "UdyamSaathi — Vernacular Voice-First AI Co-Founder",
  description:
    "WhatsApp-native voice-first GenAI co-founder for Indian micro-entrepreneurs (GHCI 27 Hackathon Prototype).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen">{children}</body>
    </html>
  );
}

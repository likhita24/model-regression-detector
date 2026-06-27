import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Model Regression Detector",
  description: "Evaluate and compare LLM coding agent performance across model versions",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <nav style={{ borderBottom: "1px solid var(--c-border)", background: "var(--c-surface)" }} className="px-6 py-3.5">
          <div className="max-w-6xl mx-auto flex items-center justify-between">
            <a href="/" className="flex items-center gap-2.5">
              <div className="w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold text-white" style={{ background: "var(--c-primary)" }}>R</div>
              <span className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>Regression Detector</span>
            </a>
            <div className="flex items-center gap-3">
              <a href="/" className="text-xs" style={{ color: "var(--c-text-muted)" }}>Runs</a>
              <a href="/compare" className="text-xs" style={{ color: "var(--c-text-muted)" }}>Compare</a>
              <a href="/problems" className="text-xs" style={{ color: "var(--c-text-muted)" }}>Problems</a>
            </div>
          </div>
        </nav>
        <main className="max-w-6xl mx-auto px-6 py-10 w-full flex-1">{children}</main>
      </body>
    </html>
  );
}

import type { Metadata } from "next";
import { WorkspaceProvider } from "@/components/workspace/WorkspaceProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Topio — Exam-Ready Notes, A4 Cheat Sheets & CBSE Papers",
  description:
    "AI-powered EdTech SaaS for Indian students and coaching institutes. Upload textbook or syllabus PDFs and get print-ready study material on Try #1.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="scroll-smooth">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Syne:wght@700;800&display=swap"
        />
      </head>
      <body className="min-h-screen text-slate-900 antialiased">
        <WorkspaceProvider>{children}</WorkspaceProvider>
      </body>
    </html>
  );
}

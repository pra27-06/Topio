import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Topio — Exam-Ready Notes, Cheat Sheets & CBSE Papers",
  description:
    "AI-powered EdTech SaaS for Indian students and coaching institutes. Upload textbook or syllabus PDFs and get print-ready study material on Try #1.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-white text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}

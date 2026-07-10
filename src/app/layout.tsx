import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Decode — JD Bias Decoder",
  description:
    "Paste a job description to reveal hidden bias and see what you actually qualify for.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}

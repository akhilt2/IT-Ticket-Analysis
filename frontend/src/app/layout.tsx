import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "Relay · IT Ticket Assistant",
  description:
    "Evidence-backed IT ticket analysis, human review, and resolution tracking.",
};
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

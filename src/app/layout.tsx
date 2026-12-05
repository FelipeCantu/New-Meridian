import type { Metadata } from "next";
import { Cinzel, Raleway } from "next/font/google";
import "./globals.css";

const cinzel = Cinzel({
  variable: "--font-cinzel",
  subsets: ["latin"],
  weight: ["400", "700", "900"],
});

const raleway = Raleway({
  variable: "--font-raleway",
  subsets: ["latin"],
  weight: ["200", "300", "400", "600"],
});

const description =
  "New Meridian forge music at the collision point of raw aggression and oceanic atmosphere.";

export const metadata: Metadata = {
  metadataBase: new URL("https://new-meridian-cyan.vercel.app"),
  title: "New Meridian — Progressive Post-Hardcore",
  description,
  // Link previews (iMessage, Discord, Instagram, X, Facebook...)
  openGraph: {
    type: "website",
    siteName: "New Meridian",
    title: "New Meridian — Progressive Post-Hardcore",
    description,
    url: "/",
    images: [
      {
        url: "/og.jpg",
        width: 1200,
        height: 630,
        alt: "New Meridian: a cracked porcelain head glowing green under a hanging lantern, crowned with blossoming branches, with reef fish swimming around it",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "New Meridian — Progressive Post-Hardcore",
    description,
    images: ["/og.jpg"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${cinzel.variable} ${raleway.variable} antialiased`}
    >
      <body>{children}</body>
    </html>
  );
}

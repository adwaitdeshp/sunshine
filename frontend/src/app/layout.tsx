import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { APP_NAME, COPYRIGHT, CREATOR, LICENSE_NAME, SOURCE_URL } from "@/lib/brand";
import { Analytics } from "@/components/Analytics";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

const DESCRIPTION = `Vedic (sidereal Lahiri) birth chart, panchang, dasha and Parashari predictions. Created by ${CREATOR}.`;

export const metadata: Metadata = {
  title: `${APP_NAME} · by ${CREATOR}`,
  description: DESCRIPTION,
  applicationName: APP_NAME,
  authors: [{ name: CREATOR }],
  creator: CREATOR,
  publisher: CREATOR,
  openGraph: { title: `${APP_NAME} by ${CREATOR}`, description: DESCRIPTION, siteName: APP_NAME, type: "website" },
  twitter: { card: "summary", title: `${APP_NAME} by ${CREATOR}`, description: DESCRIPTION },
  other: { copyright: COPYRIGHT },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-gradient-to-b from-amber-50 to-orange-50/40 text-stone-900">
        {children}
        <footer className="site-credit border-t border-amber-200 bg-white/70 py-4 text-center text-sm text-stone-600">
          <span className="font-semibold text-amber-900">{APP_NAME}</span> · Created by{" "}
          <span className="font-semibold text-amber-900">{CREATOR}</span>
          <span className="block text-xs text-stone-500">{COPYRIGHT}</span>
          <a href={SOURCE_URL} target="_blank" rel="noopener" className="mt-1 inline-block text-xs text-amber-800 underline">
            Source code ({LICENSE_NAME})
          </a>
        </footer>
        <Analytics />
      </body>
    </html>
  );
}

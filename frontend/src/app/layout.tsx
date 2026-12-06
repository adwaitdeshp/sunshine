import type { Metadata } from "next";
import {
  Geist, Geist_Mono, Noto_Sans_Bengali, Noto_Sans_Devanagari, Noto_Sans_Gujarati, Noto_Sans_Kannada, Noto_Sans_Tamil, Noto_Sans_Telugu,
} from "next/font/google";
import "./globals.css";
import { APP_NAME, COPYRIGHT, CREATOR, LICENSE_NAME, SOURCE_URL } from "@/lib/brand";
import { Analytics } from "@/components/Analytics";
import { I18nProvider } from "@/lib/i18n";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

// Devanagari (Hindi, Marathi). Self-hosted by next/font, so it looks the same on every phone.
const notoDevanagari = Noto_Sans_Devanagari({
  variable: "--font-noto-devanagari",
  subsets: ["devanagari"],
  weight: ["400", "600", "700"],
  preload: false,
});

// The other Indian scripts load only when a page actually uses them (preload: false).
const notoGujarati = Noto_Sans_Gujarati({ variable: "--font-noto-gujarati", subsets: ["gujarati"], weight: ["400", "600", "700"], preload: false });
const notoBengali = Noto_Sans_Bengali({ variable: "--font-noto-bengali", subsets: ["bengali"], weight: ["400", "600", "700"], preload: false });
const notoTamil = Noto_Sans_Tamil({ variable: "--font-noto-tamil", subsets: ["tamil"], weight: ["400", "600", "700"], preload: false });
const notoTelugu = Noto_Sans_Telugu({ variable: "--font-noto-telugu", subsets: ["telugu"], weight: ["400", "600", "700"], preload: false });
const notoKannada = Noto_Sans_Kannada({ variable: "--font-noto-kannada", subsets: ["kannada"], weight: ["400", "600", "700"], preload: false });
const INDIC_FONTS = [notoDevanagari, notoGujarati, notoBengali, notoTamil, notoTelugu, notoKannada].map((f) => f.variable).join(" ");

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
      className={`${geistSans.variable} ${geistMono.variable} ${INDIC_FONTS} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-gradient-to-b from-amber-50 to-orange-50/40 text-stone-900">
        <I18nProvider>{children}</I18nProvider>
        <div className="print-watermark" aria-hidden>Created by {CREATOR}</div>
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

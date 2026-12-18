import "katex/dist/katex.min.css";
import type { Metadata } from "next";
import "@/app/globals.css";
import { ThemeBar } from "@/components/ThemeBar";
import { Providers } from "@/components/providers";

import "./agency.css";
import { Bricolage_Grotesque, Caveat, Instrument_Sans } from "next/font/google";
const display = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-display" });
const body = Instrument_Sans({ subsets: ["latin"], variable: "--font-body" });
const note = Caveat({ subsets: ["latin"], variable: "--font-note" });

export const metadata: Metadata = {
  title: "Study Suspects",
  description: "Investigate misconceptions in your lecture materials",
};
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `try { var t=localStorage.getItem('study-suspects-theme'); document.documentElement.dataset.theme=(t==='dark'||t==='light')?t:(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'); } catch(e) { document.documentElement.dataset.theme=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'; }`,
          }}
        />
      </head>
      <body className={`${display.variable} ${body.variable} ${note.variable}`}>
        <Providers>
          <ThemeBar />
          {children}
        </Providers>
      </body>
    </html>
  );
}

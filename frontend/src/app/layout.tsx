import "katex/dist/katex.min.css";
import type { Metadata } from "next";
import "@/app/globals.css";
import { ThemeBar } from "@/components/ThemeBar";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "Study Suspects",
  description: "Investigate misconceptions in your lecture materials",
};
export default function Layout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{__html: `try { var t=localStorage.getItem('study-suspects-theme'); document.documentElement.dataset.theme=(t==='dark'||t==='light')?t:(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'); } catch(e) { document.documentElement.dataset.theme=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'; }`}} /></head>
      <body>
        <Providers><ThemeBar />{children}</Providers>
      </body>
    </html>
  );
}

import Link from "next/link";
import { AudioLines, ArrowUpRight } from "lucide-react";

export default function SiteNav({ current }: { current: "translator" | "why-this" }) {
  return (
    <nav aria-label="Main navigation" className="mb-9 flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-butter-300/70 pb-4 sm:mb-12">
      <Link href="/" className="inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-semibold tracking-tight text-neutral-900 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-butter-700">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-butter-400 bg-butter-300 text-butter-900">
          <AudioLines className="h-4 w-4" aria-hidden />
        </span>
        Understand Kamba
      </Link>
      <div className="flex items-center gap-1">
        {current === "why-this" && (
          <Link href="/" className="inline-flex min-h-11 items-center rounded-lg px-3 text-sm text-neutral-600 transition hover:bg-white/60 hover:text-neutral-900 focus-visible:outline-2 focus-visible:outline-butter-700">
            Translator
          </Link>
        )}
        <Link href="/why-this" aria-current={current === "why-this" ? "page" : undefined} className={`inline-flex min-h-11 items-center gap-1.5 rounded-lg px-3 text-sm font-medium transition focus-visible:outline-2 focus-visible:outline-butter-700 ${current === "why-this" ? "bg-butter-200/70 text-butter-900" : "text-neutral-700 hover:bg-white/60 hover:text-neutral-900"}`}>
          Why This
          {current === "translator" && <ArrowUpRight className="h-4 w-4" aria-hidden />}
        </Link>
      </div>
    </nav>
  );
}

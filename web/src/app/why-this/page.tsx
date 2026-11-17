import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpen, Languages, Mic, Volume2, Check, ArrowUpRight, FileText, Headphones, MessagesSquare, SpellCheck, Captions, Clapperboard, Megaphone, GraduationCap, Presentation, Phone, BookAudio, Film, Drama } from "lucide-react";
import SiteNav from "@/components/SiteNav";
import ContributeCta from "@/components/contribute/ContributeCta";

export const metadata: Metadata = {
  title: "Why This - Understand Kamba",
  description: "Why we are building Understand Kamba: English-Kikamba translation, speech tools, community voices, and planned translation, transcription, interpretation, subtitling, and voice-over services.",
};

const tools = [
  { icon: Languages, title: "Translate both ways", text: "Move between English and Kikamba. Try a phrase, explore its meaning, and suggest a correction when something feels wrong." },
  { icon: Mic, title: "Turn speech into text", text: "Speak Kikamba and get a written transcript. It is another way to start a translation when speaking comes more naturally than typing." },
  { icon: Volume2, title: "Hear the words", text: "Listen to translations read aloud with the available AI voices. Use the audio alongside the text as you explore the language." },
];

const services = [
  {
    icon: FileText,
    title: "Document Translation",
    text: "English-Kikamba translation for work, study, and everyday documents.",
    features: ["Business and personal documents", "Academic and technical content", "Language and cultural adaptation"],
  },
  {
    icon: Headphones,
    title: "Audio Transcription",
    text: "Turn Kikamba recordings into clear, readable text.",
    features: ["Audio and video recordings", "Time-stamped transcripts", "Speaker identification"],
  },
  {
    icon: MessagesSquare,
    title: "Interpretation",
    text: "Help Kikamba and English speakers understand each other in real time.",
    features: ["Meetings and events", "Remote and in-person sessions", "Live language support"],
  },
  {
    icon: SpellCheck,
    title: "Proofreading & AI Review",
    text: "Review writing and translations for accuracy, clarity, and natural phrasing.",
    features: ["Human review of AI translations", "Grammar and spelling checks", "Consistent tone and terminology"],
  },
  {
    icon: Captions,
    title: "Subtitling",
    text: "Make videos easier to follow with Kikamba captions and translated subtitles.",
    features: ["Kikamba and English subtitles", "SRT and VTT files", "Timing matched to your video"],
  },
  {
    icon: Mic,
    title: "Voice-Over",
    text: "Bring scripts to life with Kikamba narration for learning, media, and business.",
    features: ["Native Kikamba speakers", "Male and female voices", "Audio prepared for your project"],
  },
];

const voiceServices = [
  { icon: Megaphone, title: "Commercial Voice-Overs", text: "Kikamba audio for adverts, brand campaigns, and social media." },
  { icon: Clapperboard, title: "Film & TV Dubbing", text: "Kikamba dialogue for films, series, and online video." },
  { icon: GraduationCap, title: "E-Learning Narration", text: "Clear narration for lessons, tutorials, and training courses." },
  { icon: Presentation, title: "Corporate Voice-Overs", text: "Voice tracks for presentations, company videos, and product explainers." },
  { icon: Phone, title: "IVR & Phone Prompts", text: "Kikamba greetings, phone menus, and customer service messages." },
  { icon: BookAudio, title: "Audiobook Narration", text: "Spoken stories and books for children and adults." },
  { icon: Film, title: "Documentary Voice-Overs", text: "Narration for real stories, history, and educational films." },
  { icon: Drama, title: "Animation & Character Voices", text: "Distinct voices for cartoons, animated stories, and games." },
];

const steps = [
  { label: "Available today", title: "A place to try the language", text: "Translation, speech transcription, audio playback, and a way to contribute recordings are already part of Understand Kamba.", current: true },
  { label: "What we are building toward", title: "More voices. Better understanding.", text: "Community recordings and reviewed corrections can help us improve pronunciation, translation quality, and the range of speakers represented.", current: false },
  { label: "Planned services", title: "Language support for your projects", text: "Document translation, transcription, interpretation, proofreading, subtitling, and voice-over are the services we are preparing to offer.", current: false },
];

export default function WhyThisPage() {
  return (
    <main className="flex min-h-full flex-1 flex-col bg-gradient-to-b from-butter-100/70 via-neutral-50 to-neutral-50 px-4 pb-16 pt-8 sm:px-6 sm:pb-20 sm:pt-12">
      <div className="mx-auto w-full max-w-5xl">
        <SiteNav current="why-this" />

        <header className="mb-9 max-w-3xl sm:mb-12">
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-butter-700">Why This</p>
          <h1 className="mt-3 text-[2.25rem] font-medium leading-[1.08] tracking-tight text-neutral-900 sm:text-6xl">
            A language we live in.<br />A future we can build in it.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-neutral-600 sm:text-lg">
            A conversation at home. A story passed on. A lesson that finally makes sense.
            We are building Understand Kamba to make more of those moments possible in Kikamba,
            on the screens and tools we use every day.
          </p>
          <Link href="/" className="mt-6 inline-flex min-h-11 items-center gap-2 rounded-lg border border-butter-400 bg-butter-300 px-5 text-sm font-medium text-butter-900 transition hover:bg-butter-400 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-butter-700">
            Try the translator <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </header>

        <section aria-labelledby="introduction-heading" className="studio-frame rounded-[26px] p-1.5 sm:rounded-[30px] sm:p-2">
          <div className="rounded-[21px] bg-[#fbfaf5]/90 p-1.5 sm:rounded-[24px] sm:p-2">
            <div className="overflow-hidden rounded-2xl border border-neutral-200 bg-white">
              <div className="grid gap-5 border-b border-neutral-200 p-6 sm:p-8 md:grid-cols-[1fr_1.4fr] md:gap-10">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-butter-700">Meet Understand Kamba</p>
                  <h2 id="introduction-heading" className="mt-3 text-2xl font-medium leading-tight tracking-tight text-neutral-900 sm:text-3xl">A starting point for words, speech, and connection.</h2>
                </div>
                <p className="text-[15px] leading-7 text-neutral-600">
                  Understand Kamba is a language project bringing English-Kikamba translation,
                  speech recognition, and spoken audio into one simple workspace. If you are
                  learning, reconnecting with the language, or looking for the words to say
                  something, this is a place to begin. It is a work in progress, shaped by the
                  people who speak Kikamba and the feedback they share.
                </p>
              </div>
              <div className="grid divide-y divide-neutral-200 md:grid-cols-3 md:divide-x md:divide-y-0">
                {tools.map(({ icon: Icon, title, text }) => (
                  <div key={title} className="p-6 sm:p-8">
                    <Icon className="mb-4 h-5 w-5 text-butter-700" aria-hidden />
                    <h3 className="text-base font-medium text-neutral-900">{title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-neutral-600">{text}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section aria-labelledby="purpose-heading" className="grid gap-6 py-14 sm:py-20 md:grid-cols-[1fr_1.4fr] md:gap-14">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-butter-700">The reason behind it</p>
            <h2 id="purpose-heading" className="mt-3 text-3xl font-medium leading-tight tracking-tight text-neutral-900">Make room for Kikamba in everyday technology.</h2>
          </div>
          <div className="space-y-5 text-[15px] leading-7 text-neutral-600">
            <p>We want someone to ask a question, understand a message, or hear a story without having to leave their language behind. For us, making Kikamba easier to use digitally starts with practical things: a sentence translated, a voice understood, a word heard aloud.</p>
            <p>We also want the people behind the language to shape the tools. A useful translation needs context. A convincing voice needs more than words. The expressions, pronunciation, and experiences of Kikamba speakers belong at the centre of this work.</p>
            <div className="flex gap-3 border-l-2 border-butter-400 pl-5 text-base font-medium text-neutral-800">
              <BookOpen className="mt-1 h-5 w-5 shrink-0 text-butter-700" aria-hidden />
              <p>Our aim is simple: help people use, share, and carry Kikamba forward.</p>
            </div>
          </div>
        </section>

        <section id="services" aria-labelledby="services-heading" className="scroll-mt-8 border-t border-neutral-200 pt-10 sm:pt-12">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-butter-700">Planned services</p>
            <h2 id="services-heading" className="mt-3 text-3xl font-medium tracking-tight text-neutral-900 sm:text-4xl">Services we will offer.</h2>
            <p className="mt-4 text-[15px] leading-relaxed text-neutral-600">Kikamba language support for your documents, conversations, and content. These services are in development.</p>
          </div>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {services.map(({ icon: Icon, title, text, features }) => (
              <article key={title} className="flex flex-col rounded-2xl border border-neutral-200 bg-white p-6 shadow-sm">
                <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl border border-butter-400 bg-butter-200 text-butter-800">
                  <Icon className="h-6 w-6" aria-hidden />
                </div>
                <h3 className="text-lg font-medium tracking-tight text-neutral-900">{title}</h3>
                <p className="mb-5 mt-2 text-sm leading-relaxed text-neutral-600">{text}</p>
                <ul className="mt-auto space-y-2">
                  {features.map((feature) => (
                    <li key={feature} className="flex items-start gap-2 text-sm leading-relaxed text-neutral-700">
                      <Check className="mt-0.5 h-4 w-4 shrink-0 text-butter-700" aria-hidden />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>
              </article>
            ))}
          </div>

          <div className="mt-10 rounded-[26px] border border-butter-300 bg-butter-50 p-5 sm:mt-12 sm:p-8">
            <h3 className="text-2xl font-medium tracking-tight text-neutral-900">Kamba voice-over &amp; dubbing.</h3>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-neutral-600">Planned voice services for education, entertainment, and everyday communication.</p>
            <div className="mt-6 grid gap-4 md:grid-cols-2">
              {voiceServices.map(({ icon: Icon, title, text }) => (
                <article key={title} className="flex items-start gap-4 rounded-xl border border-butter-200 bg-white p-5">
                  <Icon className="mt-1 h-6 w-6 shrink-0 text-butter-700" aria-hidden />
                  <div>
                    <h4 className="text-base font-medium text-neutral-900">{title}</h4>
                    <p className="mt-1 text-sm leading-relaxed text-neutral-600">{text}</p>
                  </div>
                </article>
              ))}
            </div>
          </div>
          <p className="mt-3 text-xs leading-6 text-neutral-500">
            Service ideas informed by{' '}
            <a href="https://dubnsub.com/kamba-voice-over-services/" target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 rounded-sm text-butter-800 underline decoration-butter-400 underline-offset-4 hover:text-butter-900 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-butter-700">
              DUBnSUB&apos;s Kamba voice-over overview <ArrowUpRight className="h-3 w-3" aria-hidden /><span className="sr-only"> (opens in a new tab)</span>
            </a>. Understand Kamba is an independent project.
          </p>
        </section>

        <section aria-labelledby="progress-heading" className="mt-14 rounded-2xl border border-neutral-200 bg-white p-6 sm:mt-20 sm:p-8">
          <p className="text-xs font-semibold uppercase tracking-[0.14em] text-butter-700">Where we are</p>
          <h2 id="progress-heading" className="mt-3 text-2xl font-medium tracking-tight text-neutral-900 sm:text-3xl">Built a little further, together.</h2>
          <ol className="mt-7 grid gap-7 md:grid-cols-3 md:gap-8">
            {steps.map(({ label, title, text, current }, index) => (
              <li key={title}>
                <div className="mb-4 flex items-center gap-3">
                  <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full border text-xs font-medium ${current ? "border-butter-400 bg-butter-300 text-butter-900" : "border-neutral-200 bg-neutral-50 text-neutral-500"}`}>
                    {current ? <Check className="h-4 w-4" aria-hidden /> : <span aria-hidden>{index + 1}</span>}
                  </span>
                  <span className="text-xs font-medium text-neutral-600">{label}</span>
                </div>
                <h3 className="text-base font-medium text-neutral-900">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-neutral-600">{text}</p>
              </li>
            ))}
          </ol>
        </section>

        <ContributeCta />

        <footer className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-neutral-200 pt-5 text-xs text-neutral-500">
          <p>Understand Kamba &middot; Words, voices, and the people behind them.</p>
          <Link href="/" className="inline-flex min-h-11 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-neutral-700 hover:text-neutral-900 focus-visible:outline-2 focus-visible:outline-butter-700">Back to the translator <ArrowRight className="h-4 w-4" aria-hidden /></Link>
        </footer>
      </div>
    </main>
  );
}

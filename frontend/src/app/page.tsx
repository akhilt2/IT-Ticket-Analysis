"use client";

import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Layers3 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, SESSION_KEY } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [hasSession, setHasSession] = useState(false);
  const [ready, setReady] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setHasSession(Boolean(localStorage.getItem(SESSION_KEY)));
    setReady(true);
  }, []);

  async function start() {
    setStarting(true);
    setError("");
    try {
      const result = await api<{ token: string }>("/api/v1/sessions", null, {});
      localStorage.setItem(SESSION_KEY, result.token);
      router.push("/workspace/");
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Could not start a demo session. Try again.",
      );
      setStarting(false);
    }
  }

  return (
    <div className="min-h-screen">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:bg-white focus:p-3"
      >
        Skip to main content
      </a>
      <header className="bg-[#122a31] text-white">
        <div className="mx-auto flex max-w-[1360px] items-center gap-3 px-5 py-4 sm:px-8">
          <Layers3 aria-hidden size={23} className="text-[#c4e9d9]" />
          <span className="text-xl font-semibold tracking-tight">Relay</span>
        </div>
      </header>
      <main
        id="main"
        tabIndex={-1}
        className="mx-auto grid max-w-[1360px] items-center gap-9 px-5 py-10 sm:px-8 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-12 lg:py-20"
      >
        <div>
          <h1 className="max-w-[14ch] text-[clamp(2.25rem,5vw,3.75rem)] leading-[1.08]">
            Investigate support tickets
          </h1>
          <p className="page-subtitle mt-5">
            Find relevant articles and past incidents, review cited steps, and
            record what resolved the ticket.
          </p>
          {hasSession ? (
            <Button asChild className="mt-6">
              <Link href="/workspace/">Continue to workspace</Link>
            </Button>
          ) : (
            <Button
              className="mt-6"
              disabled={!ready || starting}
              onClick={start}
            >
              {starting ? "Starting session…" : "Start demo session"}
            </Button>
          )}
          <p className="mt-4 max-w-[50ch] text-sm text-muted-foreground">
            Use synthetic or deidentified data. Sessions last 24 hours.
          </p>
          {error && (
            <p role="alert" className="mt-3 text-sm text-destructive">
              {error}
            </p>
          )}
        </div>
        <figure>
          <Image
            src="/relay-procedure.png"
            alt="A Relay recommendation showing the steps to import an approved VPN profile, citations for each step, and how to verify the result."
            width={747}
            height={493}
            loading="eager"
            className="h-auto w-full"
          />
          <figcaption className="mt-2 text-sm text-muted-foreground">
            Example recommendation from the demo
          </figcaption>
        </figure>
      </main>
    </div>
  );
}

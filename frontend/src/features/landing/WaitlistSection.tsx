import { useState } from "react";
import { Button } from "../../shared/kit/button";
import { Input } from "../../shared/kit/input";
import { Badge } from "../../shared/ui";
import { type WouldUse, submitWaitlist } from "./waitlist";

const CONFIG = { url: import.meta.env.VITE_SUPABASE_URL ?? "", anonKey: import.meta.env.VITE_SUPABASE_ANON_KEY ?? "" };

const CHOICES: ReadonlyArray<readonly [WouldUse, string]> = [
  ["yes", "Yes, I would use it"],
  ["maybe", "Maybe"],
  ["no", "No"],
];

type Phase = "idle" | "sending" | "done";

export function WaitlistSection() {
  const [email, setEmail] = useState("");
  const [wouldUse, setWouldUse] = useState<WouldUse>("yes");
  const [useCase, setUseCase] = useState("");
  const [website, setWebsite] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setPhase("sending");
    setError(null);
    try {
      await submitWaitlist({ email, wouldUse, useCase, website }, CONFIG);
      setPhase("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Please try again.");
      setPhase("idle");
    }
  }

  return (
    <section id="waitlist" aria-labelledby="waitlist-title" className="mx-auto max-w-2xl scroll-mt-24 border-t border-line py-24 text-center">
      <Badge tone="mark" className="px-3 py-1 text-sm">Beta</Badge>
      <h2 id="waitlist-title" className="mt-5 text-4xl font-medium tracking-tight md:text-5xl">Would you use ExcelRAG?</h2>
      <p className="mx-auto mt-4 max-w-md text-ink-2">
        ExcelRAG is in beta. Tell us if it would help you, and join the waitlist. We write to you when it opens.
      </p>

      {phase === "done" ? (
        <p role="status" className="mt-10 rounded-2xl border border-line bg-wash px-6 py-5 text-lg">
          Thank you. You are on the list.
        </p>
      ) : (
        <form onSubmit={onSubmit} className="mt-10 space-y-6 text-left">
          <fieldset className="m-0 border-0 p-0">
            <legend className="mb-2 text-sm text-ink-2">Would you use it for your own spreadsheets?</legend>
            <div className="flex flex-wrap gap-2">
              {CHOICES.map(([value, label]) => (
                <label
                  key={value}
                  className={`cursor-pointer rounded-full border px-4 py-2 text-sm ${wouldUse === value ? "border-ink bg-ink text-page" : "border-line text-ink hover:border-ink-3"}`}
                >
                  <input type="radio" name="would-use" value={value} checked={wouldUse === value} onChange={() => setWouldUse(value)} className="sr-only" />
                  {label}
                </label>
              ))}
            </div>
          </fieldset>

          <label className="block text-sm text-ink-2">
            What would you ask your spreadsheets? (optional)
            <Input value={useCase} onChange={(e) => setUseCase(e.target.value)} maxLength={300} placeholder="Example: total GST for last month" className="mt-2" />
          </label>

          <label className="block text-sm text-ink-2">
            Email
            <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" placeholder="you@company.in" className="mt-2" />
          </label>

          {/* Honeypot: hidden from people and from screen readers; bots fill it. */}
          <div aria-hidden className="absolute left-[-9999px]">
            <label>
              Website
              <input type="text" tabIndex={-1} autoComplete="off" value={website} onChange={(e) => setWebsite(e.target.value)} />
            </label>
          </div>

          {error ? <p role="alert" className="m-0 text-sm text-red-600">{error}</p> : null}
          <Button type="submit" disabled={phase === "sending"} className="w-full py-3">
            {phase === "sending" ? "Joining…" : "Join the waitlist"}
          </Button>
          <p className="m-0 text-center text-xs text-ink-2">We use your email only for the beta. No spam.</p>
        </form>
      )}
    </section>
  );
}

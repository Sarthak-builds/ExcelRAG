export type WouldUse = "yes" | "maybe" | "no";

/** `website` is the honeypot: people never see it, bots fill it. */
export type WaitlistEntry = { email: string; wouldUse: WouldUse; useCase: string; website: string };

/** Supabase project URL and the public anon key (row-level security allows insert only). */
export type WaitlistConfig = { url: string; anonKey: string };

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export async function submitWaitlist(entry: WaitlistEntry, config: WaitlistConfig, fetchFn: typeof fetch = fetch): Promise<void> {
  if (!EMAIL.test(entry.email.trim())) throw new Error("Enter a valid email address.");
  // A bot gets the same success as a person, so it learns nothing.
  if (entry.website) return;
  // Setup (VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY) is in frontend/.env.example, not on the page.
  if (!config.url || !config.anonKey) throw new Error("The waitlist is not open right now. Please try again later.");
  const res = await fetchFn(`${config.url}/rest/v1/waitlist`, {
    method: "POST",
    headers: { apikey: config.anonKey, "Content-Type": "application/json" },
    body: JSON.stringify({ email: entry.email.trim(), would_use: entry.wouldUse, use_case: entry.useCase.trim() }),
  });
  // 409 = this email is already on the list (unique column): the person's goal is met.
  if (!res.ok && res.status !== 409) throw new Error("Could not join the waitlist. Please try again.");
}

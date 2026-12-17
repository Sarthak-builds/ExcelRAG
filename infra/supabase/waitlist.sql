-- Run once in the Supabase dashboard: SQL Editor -> New query -> paste -> Run.
-- The landing page posts to this table with the public anon key.
-- Row-level security: anyone may INSERT; nobody may SELECT with that key.
-- You read the rows in the dashboard (Table Editor), which uses your own login.

create table if not exists public.waitlist (
  id         bigint generated always as identity primary key,
  email      text not null check (char_length(email) between 5 and 254),
  would_use  text not null check (would_use in ('yes', 'maybe', 'no')),
  use_case   text check (char_length(use_case) <= 300),
  created_at timestamptz not null default now()
);

-- One row per person: a repeat signup gets HTTP 409, which the page treats as success.
create unique index if not exists waitlist_email_key on public.waitlist (lower(email));

alter table public.waitlist enable row level security;

create policy "anyone can join the waitlist"
  on public.waitlist for insert
  to anon
  with check (true);

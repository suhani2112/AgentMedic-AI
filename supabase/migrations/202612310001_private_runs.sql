create table public.agent_runs (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  recorded_at timestamptz not null default now(),
  source text not null check (source in ('Python','Browser','Fault test','Inventory','Replay')),
  label text not null check (char_length(label) between 1 and 120),
  outcome text not null check (outcome in ('Verified','Recovered','Review')),
  latency_ms integer check (latency_ms between 0 and 86400000),
  attempts smallint check (attempts between 0 and 2),
  fault text check (char_length(fault) <= 100),
  training_opt_in boolean not null default false,
  check (not training_opt_in or source in ('Python','Browser'))
);
create index agent_runs_owner_time on public.agent_runs(owner_id,recorded_at desc);
alter table public.agent_runs enable row level security;
revoke all on public.agent_runs from public, anon, authenticated;
grant select, delete on public.agent_runs to authenticated;
grant insert(source,label,outcome,latency_ms,attempts,fault,training_opt_in) on public.agent_runs to authenticated;
create policy read_own on public.agent_runs for select to authenticated
  using ((select auth.uid()) = owner_id);
create policy append_own on public.agent_runs for insert to authenticated
  with check ((select auth.uid()) = owner_id);
create policy delete_own on public.agent_runs for delete to authenticated
  using ((select auth.uid()) = owner_id);

create table public.agent_collections (
  owner_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  snapshot jsonb not null check (
    jsonb_typeof(snapshot) = 'object'
    and snapshot ?& array['text','vectors']
    and jsonb_typeof(snapshot->'text') = 'string'
    and jsonb_typeof(snapshot->'vectors') = 'array'
    and jsonb_array_length(snapshot->'vectors') between 1 and 120
    and octet_length(snapshot::text) <= 4000000
  )
);
alter table public.agent_collections enable row level security;
revoke all on public.agent_collections from public, anon, authenticated;
grant select, delete on public.agent_collections to authenticated;
grant insert(snapshot), update(snapshot) on public.agent_collections to authenticated;
create policy private_snapshot on public.agent_collections for all to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);

-- LekkeBru: real owner accounts (PIN based). Safe to run more than once.
-- Paste into Supabase > SQL Editor > New query, then Run.

create extension if not exists pgcrypto with schema extensions;

-- 1. Owners. Nobody can read or write this table from the app. Only the functions below touch it.
create table if not exists public.owners (
  spot_id text primary key check (char_length(spot_id) between 1 and 80),
  name text not null check (char_length(name) between 1 and 60),
  contact text not null check (char_length(contact) between 3 and 80),
  role text not null default 'Owner' check (role in ('Owner','Manager','Staff')),
  pin_hash text not null,
  approved boolean not null default false,
  fails int not null default 0,
  locked_until timestamptz,
  created_at timestamptz not null default now()
);
alter table public.owners enable row level security;
revoke all on public.owners from anon, authenticated;

-- 2. What owners publish (open or closed, special, menu, photos). Everyone can read it.
create table if not exists public.vendor_data (
  spot_id text primary key check (char_length(spot_id) between 1 and 80),
  data jsonb not null default '{}'::jsonb check (pg_column_size(data) < 60000),
  updated_at timestamptz not null default now()
);
alter table public.vendor_data enable row level security;
revoke all on public.vendor_data from anon, authenticated;
grant select on public.vendor_data to anon;
drop policy if exists "view vendor data" on public.vendor_data;
create policy "view vendor data" on public.vendor_data for select using (true);

-- 3. Which places have an approved owner (no private details).
drop view if exists public.claimed_spots;
create view public.claimed_spots as select spot_id from public.owners where approved;
grant select on public.claimed_spots to anon;

-- 4. Check a PIN. Five wrong tries lock that place for 15 minutes.
create or replace function public._owner_check(p_spot text, p_pin text) returns text
language plpgsql security definer set search_path = public, extensions as $$
declare o public.owners%rowtype;
begin
  select * into o from public.owners where spot_id = p_spot;
  if not found then return 'none'; end if;
  if o.locked_until is not null and o.locked_until > now() then return 'locked'; end if;
  if o.pin_hash <> crypt(coalesce(p_pin,''), o.pin_hash) then
    update public.owners set
      fails = case when fails + 1 >= 5 then 0 else fails + 1 end,
      locked_until = case when fails + 1 >= 5 then now() + interval '15 minutes' else locked_until end
      where spot_id = p_spot;
    return 'bad';
  end if;
  if not o.approved then return 'pending'; end if;
  update public.owners set fails = 0, locked_until = null where spot_id = p_spot and (fails <> 0 or locked_until is not null);
  return 'ok';
end $$;
revoke all on function public._owner_check(text, text) from public, anon, authenticated;

-- 5. Register a place. It waits until you approve it in the Table Editor.
create or replace function public.register_owner(p_spot text, p_name text, p_contact text, p_role text, p_pin text) returns text
language plpgsql security definer set search_path = public, extensions as $$
begin
  if p_spot is null or char_length(p_spot) not between 1 and 80 then return 'bad'; end if;
  if p_name is null or char_length(trim(p_name)) not between 1 and 60 then return 'bad'; end if;
  if p_contact is null or char_length(trim(p_contact)) not between 3 and 80 then return 'bad'; end if;
  if p_pin is null or char_length(p_pin) < 6 or char_length(p_pin) > 40 then return 'shortpin'; end if;
  if exists (select 1 from public.owners where spot_id = p_spot) then return 'taken'; end if;
  insert into public.owners (spot_id, name, contact, role, pin_hash)
  values (p_spot, trim(p_name), trim(p_contact), case when p_role in ('Owner','Manager','Staff') then p_role else 'Owner' end, crypt(p_pin, gen_salt('bf')));
  return 'pending';
end $$;

-- 6. Sign in: returns ok, pending, bad, locked or none.
create or replace function public.owner_login(p_spot text, p_pin text) returns text
language sql security definer set search_path = public, extensions as $$
  select public._owner_check(p_spot, p_pin)
$$;

-- 7. Save what the owner publishes (only after the PIN checks out).
create or replace function public.owner_set(p_spot text, p_pin text, p_data jsonb) returns text
language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._owner_check(p_spot, p_pin);
  if r <> 'ok' then return r; end if;
  if jsonb_typeof(p_data) <> 'object' then return 'bad'; end if;
  insert into public.vendor_data (spot_id, data, updated_at) values (p_spot, p_data, now())
  on conflict (spot_id) do update set data = excluded.data, updated_at = now();
  return 'ok';
end $$;

revoke all on function public.register_owner(text,text,text,text,text) from public;
revoke all on function public.owner_login(text,text) from public;
revoke all on function public.owner_set(text,text,jsonb) from public;
grant execute on function public.register_owner(text,text,text,text,text) to anon;
grant execute on function public.owner_login(text,text) to anon;
grant execute on function public.owner_set(text,text,jsonb) to anon;

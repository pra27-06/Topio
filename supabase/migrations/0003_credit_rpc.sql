-- Atomic Daily Credit Consumption & Auth User Bootstrap

-- Auto-create public.users + free subscription on Supabase signup
create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.users (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    coalesce(new.raw_user_meta_data ->> 'full_name', '')
  )
  on conflict (id) do nothing;

  insert into public.subscriptions (
    user_id, tier, status, daily_generation_limit, allow_institute_branding, monthly_price_inr
  )
  values (new.id, 'free', 'active', 3, false, 0)
  on conflict (user_id) do nothing;

  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_auth_user();

-- Atomic check-and-increment for daily generation limit (IST calendar day)
create or replace function public.consume_daily_credit(p_user_id uuid)
returns table (allowed boolean, remaining int, daily_limit int)
language plpgsql
security definer
set search_path = public
as $$
declare
  v_limit int;
  v_today date := (now() at time zone 'Asia/Kolkata')::date;
  v_used int;
begin
  select s.daily_generation_limit
  into v_limit
  from public.subscriptions s
  where s.user_id = p_user_id
    and s.status = 'active';

  v_limit := coalesce(v_limit, 3);

  insert into public.daily_usage (user_id, usage_date, generations_used, last_generated_at)
  values (p_user_id, v_today, 0, now())
  on conflict (user_id, usage_date) do nothing;

  update public.daily_usage
  set generations_used = generations_used + 1,
      last_generated_at = now()
  where user_id = p_user_id
    and usage_date = v_today
    and generations_used < v_limit
  returning generations_used into v_used;

  if not found then
    select generations_used into v_used
    from public.daily_usage
    where user_id = p_user_id and usage_date = v_today;

    return query select false, greatest(v_limit - coalesce(v_used, 0), 0), v_limit;
  else
    return query select true, greatest(v_limit - v_used, 0), v_limit;
  end if;
end;
$$;

-- Increment cache_hits_saved when a Rs. 0 cache hit occurs
create or replace function public.record_cache_hit(p_user_id uuid, p_cached_output_id uuid)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
  v_today date := (now() at time zone 'Asia/Kolkata')::date;
begin
  update public.cached_outputs
  set hit_count = hit_count + 1,
      last_accessed_at = now()
  where id = p_cached_output_id;

  insert into public.daily_usage (user_id, usage_date, generations_used, cache_hits_saved)
  values (p_user_id, v_today, 0, 1)
  on conflict (user_id, usage_date)
  do update set cache_hits_saved = public.daily_usage.cache_hits_saved + 1;
end;
$$;

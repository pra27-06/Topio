-- Topio v1 Row-Level Security & Storage Buckets

alter table public.users enable row level security;
alter table public.subscriptions enable row level security;
alter table public.daily_usage enable row level security;
alter table public.cbse_blueprints enable row level security;
alter table public.cached_outputs enable row level security;
alter table public.user_generations enable row level security;

-- Users: read/update own profile
create policy "Users can view own profile"
  on public.users for select
  using (auth.uid() = id);

create policy "Users can update own profile"
  on public.users for update
  using (auth.uid() = id)
  with check (auth.uid() = id);

-- Subscriptions: read own subscription
create policy "Users can view own subscription"
  on public.subscriptions for select
  using (auth.uid() = user_id);

-- Daily usage: read own usage
create policy "Users can view own daily usage"
  on public.daily_usage for select
  using (auth.uid() = user_id);

-- CBSE Blueprints: readable by all authenticated users
create policy "Authenticated users can view CBSE blueprints"
  on public.cbse_blueprints for select
  to authenticated
  using (true);

-- User generations: read own generation history
create policy "Users can view own generations"
  on public.user_generations for select
  using (auth.uid() = user_id);

-- Cached outputs: readable only if referenced by user's own generation or created by user
create policy "Users can view cached outputs they generated"
  on public.cached_outputs for select
  using (
    created_by = auth.uid()
    or exists (
      select 1 from public.user_generations ug
      where ug.cached_output_id = cached_outputs.id
        and ug.user_id = auth.uid()
    )
  );

-- Storage Buckets (private; backend service_role generates signed URLs)
insert into storage.buckets (id, name, public)
values
  ('pdf-uploads', 'pdf-uploads', false),
  ('extracted-diagrams', 'extracted-diagrams', false),
  ('generated-exports', 'generated-exports', false),
  ('institute-logos', 'institute-logos', false)
on conflict (id) do nothing;

-- Allow authenticated users to upload/read their own institute logo under {user_id}/...
create policy "Users manage own institute logo"
  on storage.objects for all
  to authenticated
  using (
    bucket_id = 'institute-logos'
    and (storage.foldername(name))[1] = auth.uid()::text
  )
  with check (
    bucket_id = 'institute-logos'
    and (storage.foldername(name))[1] = auth.uid()::text
  );

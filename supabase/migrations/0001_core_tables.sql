-- Topio v1 Core Schema
-- Includes: users, subscriptions, daily_usage, cbse_blueprints, cached_outputs, user_generations

create extension if not exists "pgcrypto";

-- Enums
do $$ begin
  create type public.user_role as enum ('student', 'institute_admin');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.plan_tier as enum ('free', 'institute_pro');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.subscription_status as enum ('active', 'past_due', 'canceled', 'trialing');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.generation_mode as enum ('school_cbse', 'college_ug');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.output_kind as enum ('school_notes', 'college_notes', 'cheat_sheet', 'cbse_paper');
exception when duplicate_object then null; end $$;

do $$ begin
  create type public.output_language as enum ('english', 'hinglish');
exception when duplicate_object then null; end $$;

-- 1. USERS (1:1 extension of auth.users + Coaching Institute Branding)
create table if not exists public.users (
  id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  full_name text,
  role public.user_role not null default 'student',
  institute_name text,
  institute_logo_path text,              -- Storage path: institute-logos/{user_id}/logo.png
  institute_header_text text,            -- Printed at top of PDFs & CBSE papers
  institute_watermark_text text,         -- Faint diagonal watermark on PDFs
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- 2. SUBSCRIPTIONS (Freemium vs Coaching Institute Pro; payment UI deferred in v1)
create table if not exists public.subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  tier public.plan_tier not null default 'free',
  status public.subscription_status not null default 'active',
  daily_generation_limit int not null default 3 check (daily_generation_limit > 0),
  allow_institute_branding boolean not null default false,
  monthly_price_inr int not null default 0 check (monthly_price_inr >= 0),
  current_period_start timestamptz not null default now(),
  current_period_end timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint uq_subscription_user unique (user_id)
);

-- 3. DAILY_USAGE (Strict atomic daily credit cap in IST)
create table if not exists public.daily_usage (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  usage_date date not null default (now() at time zone 'Asia/Kolkata')::date,
  generations_used int not null default 0 check (generations_used >= 0),
  cache_hits_saved int not null default 0 check (cache_hits_saved >= 0),
  last_generated_at timestamptz,
  constraint uq_daily_usage_user_date unique (user_id, usage_date)
);

create index if not exists idx_daily_usage_user_date
  on public.daily_usage (user_id, usage_date);

-- 4. CBSE_BLUEPRINTS (Strict CBSE Class 6-12 blueprint definitions)
create table if not exists public.cbse_blueprints (
  id uuid primary key default gen_random_uuid(),
  class_level smallint not null check (class_level between 6 and 12),
  subject text not null,
  total_marks smallint not null check (total_marks in (20, 40, 70, 80)),
  duration_minutes smallint not null check (duration_minutes > 0),
  blueprint_name text not null,
  sections jsonb not null,
  is_official boolean not null default true,
  created_at timestamptz not null default now(),
  constraint uq_cbse_blueprint unique (class_level, subject, total_marks, blueprint_name)
);

-- 5. CACHED_OUTPUTS (Hash-based Rs. 0 repeat generation cache)
create table if not exists public.cached_outputs (
  id uuid primary key default gen_random_uuid(),
  request_hash text not null unique,
  input_pdf_hashes text[] not null,
  mode public.generation_mode not null,
  class_level smallint check (class_level between 6 and 12 or class_level is null),
  subject text,
  language public.output_language not null,
  output_kind public.output_kind not null,
  blueprint_id uuid references public.cbse_blueprints(id),
  llm_model_used text not null,
  diagram_manifest jsonb not null default '[]'::jsonb,
  structured_json jsonb not null,
  base_pdf_path text,                    -- Unbranded Playwright-rendered A4 or 9:16 PDF
  base_png_path text,                    -- Unbranded 9:16 Cheat Sheet PNG
  base_pptx_path text,                   -- Unbranded python-pptx presentation
  hit_count int not null default 0 check (hit_count >= 0),
  created_by uuid references public.users(id) on delete set null,
  created_at timestamptz not null default now(),
  last_accessed_at timestamptz not null default now()
);

create index if not exists idx_cached_outputs_hash
  on public.cached_outputs (request_hash);

create index if not exists idx_cached_outputs_created_by
  on public.cached_outputs (created_by, created_at desc);

-- 6. USER_GENERATIONS (User history + institute-branded export references)
create table if not exists public.user_generations (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.users(id) on delete cascade,
  cached_output_id uuid not null references public.cached_outputs(id) on delete cascade,
  branded_pdf_path text,
  branded_png_path text,
  branded_pptx_path text,
  was_cache_hit boolean not null default false,
  created_at timestamptz not null default now()
);

create index if not exists idx_user_generations_user
  on public.user_generations (user_id, created_at desc);

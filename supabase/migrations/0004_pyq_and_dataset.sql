-- Topio v1.4: Chapter-Matched PYQ Bank & Shared Study Dataset
-- Safe, additive migration: run after 0001_core_tables.sql, 0002_rls_and_storage.sql, 0003_credit_rpc.sql.

create table if not exists public.pyq_questions (
  id uuid primary key default gen_random_uuid(),
  board text not null default 'CBSE',
  class_level int check (class_level is null or (class_level between 6 and 12)),
  subject text not null,
  subject_key text not null,
  chapter_name text not null default 'General',
  chapter_key text not null default 'general',
  exam_year int,
  source_url text,
  source_label text not null default 'Board PYQ',
  marks int,
  question_type text not null default 'Subjective',
  question_text text not null,
  answer_key text,
  hardness_score int not null default 0,
  is_board_benchmark boolean not null default false,
  content_hash text unique not null,
  created_at timestamptz not null default now()
);

create index if not exists idx_pyq_class_subject_chapter_hardness
  on public.pyq_questions (class_level, subject_key, chapter_key, hardness_score desc);

create index if not exists idx_pyq_benchmark_subject_hardness
  on public.pyq_questions (is_board_benchmark, class_level, subject_key, hardness_score desc);

create table if not exists public.shared_study_library (
  id uuid primary key default gen_random_uuid(),
  output_kind text not null,
  class_level int check (class_level is null or (class_level between 6 and 12)),
  subject text not null,
  subject_key text not null,
  chapter_names jsonb not null default '[]'::jsonb,
  difficulty text not null default 'Board-Level',
  language text not null default 'English',
  source_label text,
  payload_json jsonb not null,
  hardness_score int not null default 0,
  content_hash text unique not null,
  created_at timestamptz not null default now()
);

create index if not exists idx_shared_study_lookup
  on public.shared_study_library (subject_key, output_kind, class_level, hardness_score desc);

alter table public.pyq_questions enable row level security;
alter table public.shared_study_library enable row level security;

drop policy if exists "Authenticated users can read PYQ dataset" on public.pyq_questions;
create policy "Authenticated users can read PYQ dataset"
  on public.pyq_questions for select
  to authenticated
  using (true);

drop policy if exists "Authenticated users can read shared study library" on public.shared_study_library;
create policy "Authenticated users can read shared study library"
  on public.shared_study_library for select
  to authenticated
  using (true);

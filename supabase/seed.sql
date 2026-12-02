-- Seed official CBSE Blueprints (Classes 6-12)

insert into public.cbse_blueprints (
  class_level, subject, total_marks, duration_minutes, blueprint_name, sections, is_official
) values
(
  10,
  'Science',
  80,
  180,
  'CBSE Class 10 Science Board Pattern (80M)',
  '[
    {"section": "A", "question_type": "mcq", "count": 16, "marks_each": 1, "internal_choice_count": 0},
    {"section": "A", "question_type": "assertion_reason", "count": 4, "marks_each": 1, "internal_choice_count": 0},
    {"section": "B", "question_type": "short_answer", "count": 6, "marks_each": 2, "internal_choice_count": 2},
    {"section": "C", "question_type": "short_answer", "count": 7, "marks_each": 3, "internal_choice_count": 2},
    {"section": "D", "question_type": "long_answer", "count": 3, "marks_each": 5, "internal_choice_count": 3},
    {"section": "E", "question_type": "case_study", "count": 3, "marks_each": 4, "internal_choice_count": 3}
  ]'::jsonb,
  true
),
(
  10,
  'Mathematics',
  80,
  180,
  'CBSE Class 10 Mathematics Standard (80M)',
  '[
    {"section": "A", "question_type": "mcq", "count": 18, "marks_each": 1, "internal_choice_count": 0},
    {"section": "A", "question_type": "assertion_reason", "count": 2, "marks_each": 1, "internal_choice_count": 0},
    {"section": "B", "question_type": "short_answer", "count": 5, "marks_each": 2, "internal_choice_count": 2},
    {"section": "C", "question_type": "short_answer", "count": 6, "marks_each": 3, "internal_choice_count": 2},
    {"section": "D", "question_type": "long_answer", "count": 4, "marks_each": 5, "internal_choice_count": 2},
    {"section": "E", "question_type": "case_study", "count": 3, "marks_each": 4, "internal_choice_count": 3}
  ]'::jsonb,
  true
),
(
  12,
  'Physics',
  70,
  180,
  'CBSE Class 12 Physics Board Pattern (70M)',
  '[
    {"section": "A", "question_type": "mcq", "count": 12, "marks_each": 1, "internal_choice_count": 0},
    {"section": "A", "question_type": "assertion_reason", "count": 4, "marks_each": 1, "internal_choice_count": 0},
    {"section": "B", "question_type": "short_answer", "count": 5, "marks_each": 2, "internal_choice_count": 1},
    {"section": "C", "question_type": "short_answer", "count": 7, "marks_each": 3, "internal_choice_count": 1},
    {"section": "D", "question_type": "case_study", "count": 2, "marks_each": 4, "internal_choice_count": 2},
    {"section": "E", "question_type": "long_answer", "count": 3, "marks_each": 5, "internal_choice_count": 3}
  ]'::jsonb,
  true
),
(
  8,
  'Science',
  40,
  90,
  'CBSE Class 8 Science Unit Test (40M)',
  '[
    {"section": "A", "question_type": "mcq", "count": 8, "marks_each": 1, "internal_choice_count": 0},
    {"section": "A", "question_type": "assertion_reason", "count": 2, "marks_each": 1, "internal_choice_count": 0},
    {"section": "B", "question_type": "short_answer", "count": 4, "marks_each": 2, "internal_choice_count": 1},
    {"section": "C", "question_type": "short_answer", "count": 4, "marks_each": 3, "internal_choice_count": 1},
    {"section": "D", "question_type": "long_answer", "count": 2, "marks_each": 5, "internal_choice_count": 1}
  ]'::jsonb,
  true
)
on conflict do nothing;

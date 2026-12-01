-- =========================================================
-- M&A Deal Intelligence & AI Evaluation - database schema
-- Run in Supabase: SQL Editor > New query > paste > Run
-- Safe to run in the same project as other dashboards: it only creates new tables.
-- =========================================================

-- ---------------------------------------------------------
-- Acquisition targets in the corporate development pipeline
-- ---------------------------------------------------------
create table if not exists public.ma_targets (
    id                  bigint generated always as identity primary key,
    user_id             uuid not null default auth.uid() references auth.users (id) on delete cascade,
    target_id           text not null,                 -- e.g. T-07
    company             text not null,
    sector              text not null,
    hq_country          text not null,
    business_model      text not null,
    deal_type           text not null check (deal_type in ('Acquisition', 'Minority investment', 'Strategic partnership')),
    stage               text not null check (stage in ('Screening', 'Initial review', 'Due diligence',
                                                       'IC approval', 'Signed', 'Closed', 'Passed')),
    revenue_ltm_musd    numeric(10, 1) not null check (revenue_ltm_musd >= 0),
    revenue_growth_pct  numeric(6, 1) not null,
    gross_margin_pct    numeric(5, 1) not null,
    ebitda_margin_pct   numeric(6, 1) not null,
    nrr_pct             numeric(5, 1) not null,
    top_customer_pct    numeric(5, 1) not null check (top_customer_pct between 0 and 100),
    customers           integer not null check (customers >= 0),
    employees           integer not null check (employees >= 0),
    strategic_fit       integer not null check (strategic_fit between 1 and 5),
    asking_ev_musd      numeric(10, 1) not null check (asking_ev_musd >= 0),
    risk_financial      integer not null check (risk_financial between 1 and 5),
    risk_commercial     integer not null check (risk_commercial between 1 and 5),
    risk_technology     integer not null check (risk_technology between 1 and 5),
    risk_legal          integer not null check (risk_legal between 1 and 5),
    risk_integration    integer not null check (risk_integration between 1 and 5),
    created_at          timestamptz not null default now(),
    unique (user_id, target_id)
);

-- ---------------------------------------------------------
-- AI agent evaluation: one row per test case and agent
-- ---------------------------------------------------------
create table if not exists public.ai_eval_cases (
    id                   bigint generated always as identity primary key,
    user_id              uuid not null default auth.uid() references auth.users (id) on delete cascade,
    case_id              text not null,                -- e.g. EV-014 (same id for both agents)
    agent                text not null,
    task_type            text not null check (task_type in ('Valuation (comps)', 'DCF review',
                                  'Financial statement analysis', 'Due diligence risk scan', 'Investment memo summary')),
    difficulty           text not null check (difficulty in ('Easy', 'Medium', 'Hard')),
    target_id            text not null,
    prompt_summary       text not null,
    expected_value_musd  numeric(12, 1),               -- ground truth for numeric tasks
    agent_value_musd     numeric(12, 1),               -- value produced by the agent
    expected_risks       integer check (expected_risks >= 0),
    risks_identified     integer check (risks_identified >= 0),
    reasoning_score      integer check (reasoning_score between 1 and 5),
    hallucination        boolean not null default false,
    grader_notes         text,
    created_at           timestamptz not null default now(),
    unique (user_id, case_id, agent)
);

-- ---------------------------------------------------------
-- Row Level Security: every user only sees their own data
-- ---------------------------------------------------------
alter table public.ma_targets enable row level security;
alter table public.ai_eval_cases enable row level security;

drop policy if exists "read own targets" on public.ma_targets;
create policy "read own targets" on public.ma_targets
    for select to authenticated using ((select auth.uid()) = user_id);

drop policy if exists "insert own targets" on public.ma_targets;
create policy "insert own targets" on public.ma_targets
    for insert to authenticated with check ((select auth.uid()) = user_id);

drop policy if exists "read own eval cases" on public.ai_eval_cases;
create policy "read own eval cases" on public.ai_eval_cases
    for select to authenticated using ((select auth.uid()) = user_id);

drop policy if exists "insert own eval cases" on public.ai_eval_cases;
create policy "insert own eval cases" on public.ai_eval_cases
    for insert to authenticated with check ((select auth.uid()) = user_id);

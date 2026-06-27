-- Run this in your Supabase SQL Editor

-- Users table (extends Supabase auth.users)
create table public.profiles (
  id uuid references auth.users(id) on delete cascade primary key,
  username text unique not null,
  created_at timestamptz default now()
);

-- Polls table
create table public.polls (
  id uuid default gen_random_uuid() primary key,
  creator_id uuid references public.profiles(id) on delete cascade not null,
  question text not null,
  options jsonb not null,           -- ["Option A", "Option B", ...]
  status text default 'active' check (status in ('active', 'closed')),
  visibility text default 'public' check (visibility in ('public', 'team', 'private')),
  closes_at timestamptz,
  created_at timestamptz default now()
);

-- Votes table
create table public.votes (
  id uuid default gen_random_uuid() primary key,
  poll_id uuid references public.polls(id) on delete cascade not null,
  voter_id uuid references public.profiles(id) on delete cascade not null,
  option_index integer not null,
  voted_at timestamptz default now(),
  unique(poll_id, voter_id)         -- one vote per user per poll
);

-- Indexes
create index on public.votes(poll_id);
create index on public.polls(creator_id);
create index on public.polls(status);

-- Row-Level Security
alter table public.profiles enable row level security;
alter table public.polls enable row level security;
alter table public.votes enable row level security;

-- Profiles: users can read all, only update own
create policy "Profiles are viewable by everyone" on public.profiles for select using (true);
create policy "Users can update own profile" on public.profiles for update using (auth.uid() = id);
create policy "Users can insert own profile" on public.profiles for insert with check (auth.uid() = id);

-- Polls: public polls visible to all; only creator can delete
create policy "Public polls are visible" on public.polls for select
  using (visibility = 'public' or creator_id = auth.uid());
create policy "Authenticated users can create polls" on public.polls for insert
  with check (auth.uid() is not null);
create policy "Creators can update own polls" on public.polls for update
  using (creator_id = auth.uid());
create policy "Creators can delete own polls" on public.polls for delete
  using (creator_id = auth.uid());

-- Votes: voters can see all votes on public polls; can only insert own vote
create policy "Votes on public polls are readable" on public.votes for select using (true);
create policy "Authenticated users can vote" on public.votes for insert
  with check (auth.uid() = voter_id);

-- Helper view: vote counts per option per poll
create or replace view public.poll_results as
  select
    v.poll_id,
    v.option_index,
    count(*) as vote_count,
    p.question,
    p.options,
    p.status
  from public.votes v
  join public.polls p on p.id = v.poll_id
  group by v.poll_id, v.option_index, p.question, p.options, p.status;

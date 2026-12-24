-- Giáo xứ Hà Úc: Supabase database bootstrap + administrator allowlist.
-- Run this entire script in Supabase SQL Editor. Safe to re-run.
create table if not exists public.site_content (
  id integer primary key check (id = 1),
  payload jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.site_content enable row level security;

create table if not exists public.site_admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.site_admins enable row level security;

create or replace function public.is_site_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.site_admins
    where user_id = (select auth.uid())
  );
$$;
revoke all on function public.is_site_admin() from public;
grant execute on function public.is_site_admin() to authenticated;

drop policy if exists "Public can read site content" on public.site_content;
create policy "Public can read site content"
  on public.site_content for select to anon, authenticated
  using (id = 1);

drop policy if exists "Authenticated admins can manage site content" on public.site_content;
drop policy if exists "Only site admins can manage content" on public.site_content;
create policy "Only site admins can manage content"
  on public.site_content for all to authenticated
  using (id = 1 and public.is_site_admin())
  with check (id = 1 and public.is_site_admin());

insert into public.site_content (id, payload)
values (
  1,
  jsonb_build_object(
    'posts', '[]'::jsonb,
    'gallery', '[]'::jsonb,
    'schedule', jsonb_build_array(
      jsonb_build_object('id', 1, 'day', 'Ngày thường', 'time', '05g00 · 18g30', 'note', 'Nguồn: giole.vn'),
      jsonb_build_object('id', 2, 'day', 'Thứ Bảy', 'time', '05g00 · 18g30', 'note', 'Nguồn: giole.vn'),
      jsonb_build_object('id', 3, 'day', 'Chúa Nhật', 'time', '05g30 · 08g00 · 17g30', 'note', 'Nguồn: giole.vn')
    ),
    'settings', jsonb_build_object(
      'siteName', 'GIÁO XỨ HÀ ÚC',
      'diocese', 'GIÁO PHẬN HUẾ',
      'heroEyebrow', 'Trong tình yêu Đức Kitô',
      'heroTitle', 'Giáo xứ Hà Úc',
      'heroText', 'Hiệp thông trong đức tin – Sống yêu thương – Cùng nhau xây dựng cộng đoàn ngày càng vững mạnh.',
      'introTitle', 'Cộng đoàn Đức tin Giáo xứ Hà Úc',
      'introText', 'Giáo xứ là mái nhà chung, nơi mọi người cùng quy tụ để cầu nguyện, cử hành phụng vụ, học hỏi Lời Chúa và sống tinh thần bác ái.',
      'address', 'Địa chỉ giáo xứ – cần bổ sung chính xác',
      'phone', 'Chưa cập nhật',
      'social', 'Chưa cập nhật',
      'mapUrl', ''
    )
  )
)
on conflict (id) do nothing;

-- After creating the trusted user in Supabase Authentication > Users,
-- copy that user's UUID and run:
-- insert into public.site_admins (user_id)
-- values ('PASTE-AUTH-USER-UUID-HERE')
-- on conflict (user_id) do nothing;
--
-- Disable public sign-ups in Authentication settings. Only allowlisted
-- accounts in site_admins can open the admin panel or modify site_content.

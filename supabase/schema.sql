-- Giáo xứ Hà Úc: Supabase database bootstrap
-- Run this entire script once in Supabase Dashboard > SQL Editor.

create table if not exists public.site_content (
  id integer primary key check (id = 1),
  payload jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

alter table public.site_content enable row level security;

drop policy if exists "Public can read site content" on public.site_content;
create policy "Public can read site content"
  on public.site_content for select
  to anon, authenticated
  using (id = 1);

drop policy if exists "Authenticated admins can manage site content" on public.site_content;
create policy "Authenticated admins can manage site content"
  on public.site_content for all
  to authenticated
  using (id = 1)
  with check (id = 1);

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

-- IMPORTANT:
-- Disable public sign-ups in Supabase Authentication settings.
-- Create trusted administrator accounts manually in Authentication > Users.
-- This policy grants write access to authenticated users, so only create accounts
-- for trusted site administrators. For multi-role editorial access, add role checks.

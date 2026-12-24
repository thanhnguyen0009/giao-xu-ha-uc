# Website Giáo xứ Hà Úc

Website giới thiệu, tin tức, thư viện hình ảnh và lịch Thánh lễ.

## Supabase setup

1. Open Supabase project: https://supabase.com/dashboard/project/zhitfalwpjhnzarzfpsc
2. Go to SQL Editor, create a query, paste and run `supabase/schema.sql`.
3. In Authentication settings, disable public sign-ups.
4. In Authentication > Users, create the trusted administrator user with email and password.
5. Open the website and sign in using that email/password.

The frontend uses the Supabase project URL and publishable key. The publishable key is intended for browser use; database access is controlled by Row Level Security.

## Data model

The current CMS stores posts, gallery entries, mass schedules, and site settings in one JSONB row in `public.site_content`. This preserves the existing editor UI while moving persistence from browser localStorage to shared PostgreSQL.

## Security notes

- Never put a Supabase secret/service_role key in frontend code.
- Disable public sign-ups and create accounts only for trusted administrators.
- The included RLS policy allows authenticated users to edit site content. Do not create ordinary public user accounts until role-based policies are implemented.
- Uploaded gallery images in this prototype are still stored as data URLs in the JSON payload; a later iteration should move them to Supabase Storage.

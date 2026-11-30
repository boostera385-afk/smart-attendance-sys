-- Only the allowlisted attendance cameras (web/src/lib/attendance-cameras.ts) may be on.
-- One-time cleanup: switch every other camera Off so the worker stops processing it.
update public.cameras
set role = 'disabled'
where role <> 'disabled'
  and not (
    ezviz_serial = 'BD7961400'
    or name ilike '%outdoor%'
    or name ilike '%BD7961400%'
  );

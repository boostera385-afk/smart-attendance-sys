-- Leave on days off (weekly off, holiday): never create a request, including half days.
-- Rejecting / cancelling never re-validates dates, so old requests can always be closed.
create or replace function public.leaves_before_write() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  working int;
begin
  if tg_op = 'UPDATE' and new.status not in ('pending', 'approved') then return new; end if;

  if new.half_day and new.end_date <> new.start_date then
    raise exception 'half-day leave must be a single date';
  end if;
  working := public.scheduled_days(new.employee_id, new.start_date, new.end_date);
  if working = 0 then
    raise exception 'You are already off on the selected date(s), so no leave is needed. Choose a working day.';
  end if;
  new.days := case when new.half_day then 0.5 else working end;

  if exists (
    select 1 from public.leaves l
    where l.employee_id = new.employee_id and l.id <> new.id
      and l.status in ('pending', 'approved')
      and daterange(l.start_date, l.end_date, '[]') && daterange(new.start_date, new.end_date, '[]')
  ) and new.status in ('pending', 'approved') then
    raise exception 'overlaps an existing leave request';
  end if;
  return new;
end $$;

-- The signed-in employee's own days off in a range (max 400 days), for the request form.
create or replace function public.my_days_off(p_from date, p_to date) returns date[]
language sql stable security definer set search_path = '' as $$
  select coalesce(array_agg(g.d::date order by g.d), '{}')
  from generate_series(p_from, least(p_to, p_from + 400), interval '1 day') g(d)
  where public.current_employee_id() is not null
    and public.scheduled_days(public.current_employee_id(), g.d::date, g.d::date) = 0
$$;
revoke execute on function public.my_days_off(date, date) from public, anon;
grant execute on function public.my_days_off(date, date) to authenticated;

import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { EmptyState, Notice, PageHeader } from "@/components/form-bits";
import { getViewer, isAdminRole } from "@/lib/auth";
import { addDays, localToIso, todayLocal, TZ } from "@/lib/format";
import { createAdminClient } from "@/lib/supabase/admin";
import { createClient } from "@/lib/supabase/server";

export const metadata: Metadata = { title: "Camera test" };

const LIMIT = 300;
const time = new Intl.DateTimeFormat("en-GB", { timeZone: TZ, hour: "2-digit", minute: "2-digit", second: "2-digit" });
const pct = (n: number | null) => (n == null ? "—" : `${Math.round(n * 100)}%`);
const cameraName = (c: unknown) => (c as { name: string } | null)?.name ?? "—";

async function CameraTest({ searchParams }: { searchParams: PageProps<"/camera-test">["searchParams"] }) {
  const v = await getViewer();
  if (!isAdminRole(v.role)) redirect("/me");
  const sp = await searchParams;
  const today = todayLocal();
  const valid = typeof sp.date === "string" && /^\d{4}-\d{2}-\d{2}$/.test(sp.date) && !Number.isNaN(Date.parse(sp.date));
  const date = valid ? (sp.date as string) : today;
  const from = localToIso(date, "00:00");
  const to = localToIso(addDays(date, 1), "00:00");

  const supabase = await createClient();
  const [seen, unknown, emps] = await Promise.all([
    supabase.from("attendance_events").select("id, type, occurred_at, employee_id, confidence, snapshot_path, cameras(name)")
      .eq("shadow", true).gte("occurred_at", from).lt("occurred_at", to).order("occurred_at", { ascending: false }).limit(LIMIT),
    supabase.from("unknown_faces").select("id, status, occurred_at, best_match_employee_id, best_match_score, assigned_employee_id, snapshot_path, cameras(name)")
      .gte("occurred_at", from).lt("occurred_at", to).order("occurred_at", { ascending: false }).limit(LIMIT),
    supabase.from("employees").select("id, full_name"),
  ]);
  const error = seen.error ?? unknown.error ?? emps.error;
  if (error) return <Notice tone="danger">Could not load the test results: {error.message}</Notice>;

  const names = new Map((emps.data ?? []).map((e) => [e.id, e.full_name as string]));
  const nameOf = (id: string | null) => (id ? (names.get(id) ?? "Former employee") : "—");
  const sightings = seen.data ?? [];
  const strangers = unknown.data ?? [];
  const paths = [...sightings, ...strangers].map((r) => r.snapshot_path).filter(Boolean) as string[];
  const signed = paths.length ? (await createAdminClient().storage.from("snapshots").createSignedUrls(paths, 600)).data ?? [] : [];
  const url = new Map(signed.map((s) => [s.path, s.signedUrl]));

  const rows = [
    ...sightings.map((e) => ({
      key: `e${e.id}`,
      at: e.occurred_at as string,
      known: true,
      who: nameOf(e.employee_id),
      score: e.confidence as number | null,
      camera: cameraName(e.cameras),
      note: e.type === "check_in" ? "First match of the day" : "Seen again",
      image: e.snapshot_path ? url.get(e.snapshot_path) : undefined,
    })),
    ...strangers.map((u) => ({
      key: `u${u.id}`,
      at: u.occurred_at as string,
      known: false,
      who: "Unknown",
      score: u.best_match_score as number | null,
      camera: cameraName(u.cameras),
      note:
        u.status === "assigned" ? `Reviewed: ${nameOf(u.assigned_employee_id)}`
        : u.status === "ignored" ? "Reviewed: ignored"
        : u.best_match_employee_id ? `Closest: ${nameOf(u.best_match_employee_id)}`
        : "Waiting for review",
      image: u.snapshot_path ? url.get(u.snapshot_path) : undefined,
    })),
  ].sort((a, b) => Date.parse(b.at) - Date.parse(a.at));

  const scores = (known: boolean) => rows.filter((r) => r.known === known && r.score != null).map((r) => r.score as number);
  const good = scores(true);
  const bad = scores(false);
  const stats = [
    ["People matched", String(new Set(sightings.map((s) => s.employee_id)).size)],
    ["Matches", String(sightings.length)],
    ["Lowest match score", good.length ? pct(Math.min(...good)) : "—"],
    ["Unknown faces", String(strangers.length)],
    ["Highest unknown score", bad.length ? pct(Math.max(...bad)) : "—"],
  ];

  return (
    <div className="flex flex-col gap-4">
      <form className="flex flex-wrap items-center gap-2">
        <Input key={date} type="date" name="date" aria-label="Day" defaultValue={date} max={today} className="w-44" />
        <Button type="submit" variant="outline">Show</Button>
      </form>
      <dl className="grid grid-cols-2 gap-3 text-sm lg:grid-cols-5">
        {stats.map(([label, value]) => (
          <div key={label} className="rounded-xl border bg-card/60 p-3">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="font-mono text-lg">{value}</dd>
          </div>
        ))}
      </dl>
      {(sightings.length === LIMIT || strangers.length === LIMIT) && (
        <Notice>Only the latest {LIMIT} matches and {LIMIT} unknown faces of this day are shown and counted.</Notice>
      )}
      <Card>
        <CardContent>
          {!rows.length ? (
            <EmptyState title="No camera test results">
              Results appear here while the recognition worker is streaming in camera test mode.
            </EmptyState>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Photo</TableHead>
                  <TableHead>Time</TableHead>
                  <TableHead>Person</TableHead>
                  <TableHead>Score</TableHead>
                  <TableHead>Camera</TableHead>
                  <TableHead>Result</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((r) => (
                  <TableRow key={r.key}>
                    <TableCell>
                      {r.image ? (
                        // eslint-disable-next-line @next/next/no-img-element -- short-lived signed URL
                        <img src={r.image} alt={`Camera photo: ${r.who}`} className="size-12 rounded-lg bg-muted object-cover" />
                      ) : (
                        <span className="text-xs text-muted-foreground">No photo</span>
                      )}
                    </TableCell>
                    <TableCell className="font-mono">{time.format(new Date(r.at))}</TableCell>
                    <TableCell className="font-medium">{r.who}</TableCell>
                    <TableCell className="font-mono">{pct(r.score)}</TableCell>
                    <TableCell>{r.camera}</TableCell>
                    <TableCell>
                      <Badge variant={r.known ? "default" : "outline"}>{r.known ? "Matched" : "Not matched"}</Badge>
                      <span className="ml-2 text-xs text-muted-foreground">{r.note}</span>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function CameraTestPage({ searchParams }: PageProps<"/camera-test">) {
  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6">
      <PageHeader
        title="Camera test"
        description="Who the camera recognised and who it didn't, with match scores. Test results never change attendance or payroll."
      />
      <Suspense fallback={<Skeleton className="h-96 rounded-xl" />}>
        <CameraTest searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

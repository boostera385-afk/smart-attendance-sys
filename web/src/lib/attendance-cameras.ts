/**
 * Which cameras may be used for attendance. Developer-controlled: edit this file to change it.
 *
 * Every camera not listed here stays "Off" — the worker never processes it.
 * An entry matches a camera by exact EZVIZ serial, or by name (case-insensitive, substring).
 * Keep in sync with worker/recognizer/main.py (same constants).
 */
export const MAX_ATTENDANCE_CAMERAS = 2;

// Dec 2026 accuracy test: Outdoor only. Add "BD7961400" (H6C) after checking a day of EZVIZ traffic.
export const ATTENDANCE_CAMERA_ALLOWLIST = ["Outdoor"];

export function isAttendanceCameraAllowed(cam: { name: string; ezviz_serial: string | null }): boolean {
  const name = cam.name.toLowerCase();
  return ATTENDANCE_CAMERA_ALLOWLIST.some((e) => cam.ezviz_serial === e || name.includes(e.toLowerCase()));
}

// School-year calculation — mirrors backend logic
// Aug-Dec: starting year = current year
// Jan-Jul: starting year = previous year
// Returns 2-char string e.g. "25"
export function currentSchoolYear(): string {
  const today = new Date();
  const year = today.getFullYear();
  const start = today.getMonth() >= 7 ? year : year - 1; // month is 0-indexed
  return String(start).slice(-2);
}

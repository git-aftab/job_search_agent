const BASE = "";

export interface Job {
  company: string;
  title: string;
  url: string;
  source: string;
  location: string;
  description: string;
  seniority: string;
  posted_at: string;
  score: number;
  score_reason: string;
  authenticity_score: number;
  red_flags: string[];
  notified: boolean;
  created_at: string;
}

export interface Profile {
  skills: string[];
  roles: string[];
  experience_level: string;
  locations: string[];
  exclude_keywords: string[];
}

export interface Stats {
  total: number;
  new_today: number;
  avg_score: number;
  flagged: number;
  by_source: Record<string, number>;
}

export interface PipelineStatus {
  running: boolean;
  logs: string[];
  last_run_at: string | null;
}

export interface Settings {
  min_score: number;
  telegram_configured: boolean;
  llm_provider: string;
  llm_model: string;
}

export async function fetchJobs(params?: {
  source?: string;
  min_score?: number;
  location?: string;
  sort_by?: string;
  page?: number;
}): Promise<{ jobs: Job[]; total: number; page: number; per_page: number }> {
  const sp = new URLSearchParams();
  if (params?.source) sp.set("source", params.source);
  if (params?.min_score) sp.set("min_score", String(params.min_score));
  if (params?.location) sp.set("location", params.location);
  if (params?.sort_by) sp.set("sort_by", params.sort_by);
  if (params?.page) sp.set("page", String(params.page));
  const res = await fetch(`${BASE}/api/jobs?${sp}`);
  return res.json();
}

export async function fetchStats(): Promise<Stats> {
  const res = await fetch(`${BASE}/api/jobs/stats`);
  return res.json();
}

export async function fetchProfile(): Promise<Profile | null> {
  const res = await fetch(`${BASE}/api/profile`);
  const data = await res.json();
  return data.profile;
}

export async function saveProfile(profile: Profile): Promise<void> {
  await fetch(`${BASE}/api/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  });
}

export async function uploadResume(file: File): Promise<Profile | null> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/api/profile/resume`, { method: "POST", body: form });
  const data = await res.json();
  if (data.error) throw new Error(data.error);
  return data.profile;
}

export async function triggerRun(): Promise<void> {
  await fetch(`${BASE}/api/run`, { method: "POST" });
}

export async function fetchRunStatus(): Promise<PipelineStatus> {
  const res = await fetch(`${BASE}/api/run/status`);
  return res.json();
}

export async function fetchSettings(): Promise<Settings> {
  const res = await fetch(`${BASE}/api/settings`);
  return res.json();
}

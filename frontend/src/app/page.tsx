"use client";

import { useEffect, useState, useCallback } from "react";
import { fetchJobs, fetchStats, type Job, type Stats } from "@/lib/api";
import { Briefcase, MapPin, Shield, AlertTriangle, ExternalLink, TrendingUp, Users, Flag } from "lucide-react";
import clsx from "clsx";

function ScoreBadge({ score, label }: { score: number; label: string }) {
  const color = score >= 70 ? "bg-green-100 text-green-800" : score >= 40 ? "bg-yellow-100 text-yellow-800" : "bg-red-100 text-red-800";
  return (
    <span className={clsx("inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium", color)}>
      {label}: {score}
    </span>
  );
}

function SourceBadge({ source }: { source: string }) {
  const colors: Record<string, string> = {
    remoteok: "bg-purple-100 text-purple-800",
    remotive: "bg-blue-100 text-blue-800",
    jsearch: "bg-indigo-100 text-indigo-800",
    greenhouse: "bg-green-100 text-green-800",
    lever: "bg-orange-100 text-orange-800",
    ashby: "bg-pink-100 text-pink-800",
    arbeitnow: "bg-teal-100 text-teal-800",
    themuse: "bg-cyan-100 text-cyan-800",
    gmail: "bg-red-100 text-red-800",
  };
  return (
    <span className={clsx("inline-flex items-center px-2 py-0.5 rounded text-xs font-medium", colors[source] || "bg-gray-100 text-gray-800")}>
      {source}
    </span>
  );
}

function StatCard({ icon: Icon, label, value, color }: { icon: any; label: string; value: string | number; color: string }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5">
      <div className="flex items-center gap-3">
        <div className={clsx("p-2 rounded-lg", color)}>
          <Icon size={20} />
        </div>
        <div>
          <p className="text-2xl font-bold">{value}</p>
          <p className="text-sm text-gray-500">{label}</p>
        </div>
      </div>
    </div>
  );
}

function JobCard({ job }: { job: Job }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <SourceBadge source={job.source} />
            {job.red_flags.length > 0 && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-red-50 text-red-700">
                <AlertTriangle size={12} />
                {job.red_flags.length} flag{job.red_flags.length > 1 ? "s" : ""}
              </span>
            )}
          </div>
          <h3 className="text-lg font-semibold text-gray-900 truncate">{job.title}</h3>
          <p className="text-sm text-gray-600 font-medium">{job.company}</p>
          <div className="flex items-center gap-1 text-sm text-gray-500 mt-1">
            <MapPin size={14} />
            {job.location || "Not specified"}
          </div>
          {job.score_reason && (
            <p className="text-sm text-gray-500 mt-2 line-clamp-2">{job.score_reason}</p>
          )}
          {job.red_flags.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {job.red_flags.map((flag, i) => (
                <span key={i} className="text-xs bg-red-50 text-red-600 px-2 py-0.5 rounded">
                  {flag}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>
      <div className="flex items-center justify-between mt-4 pt-3 border-t border-gray-100">
        <div className="flex gap-2">
          <ScoreBadge score={job.score} label="Match" />
          <ScoreBadge score={job.authenticity_score} label="Auth" />
        </div>
        <a
          href={job.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
        >
          Apply <ExternalLink size={14} />
        </a>
      </div>
    </div>
  );
}

const SOURCES = ["all", "remoteok", "remotive", "jsearch", "greenhouse", "lever", "ashby", "arbeitnow", "themuse", "gmail"];
const SORT_OPTIONS = [
  { value: "score", label: "Match Score" },
  { value: "date", label: "Newest" },
  { value: "authenticity", label: "Authenticity" },
];

export default function Dashboard() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [source, setSource] = useState("all");
  const [sortBy, setSortBy] = useState("score");
  const [minScore, setMinScore] = useState(0);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [jobsData, statsData] = await Promise.all([
        fetchJobs({
          source: source === "all" ? undefined : source,
          sort_by: sortBy,
          min_score: minScore,
          page,
        }),
        fetchStats(),
      ]);
      setJobs(jobsData.jobs);
      setTotal(jobsData.total);
      setStats(statsData);
    } catch {
      // API not running
    }
    setLoading(false);
  }, [source, sortBy, minScore, page]);

  useEffect(() => { load(); }, [load]);

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
        <p className="text-gray-500 mt-1">Your job matches at a glance</p>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <StatCard icon={Briefcase} label="Total Jobs" value={stats.total} color="bg-blue-50 text-blue-600" />
          <StatCard icon={Users} label="New Today" value={stats.new_today} color="bg-green-50 text-green-600" />
          <StatCard icon={TrendingUp} label="Avg Score" value={stats.avg_score} color="bg-purple-50 text-purple-600" />
          <StatCard icon={Flag} label="Flagged" value={stats.flagged} color="bg-red-50 text-red-600" />
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 mb-6">
        <div className="flex flex-wrap items-center gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Source</label>
            <select
              value={source}
              onChange={(e) => { setSource(e.target.value); setPage(1); }}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            >
              {SOURCES.map((s) => (
                <option key={s} value={s}>{s === "all" ? "All Sources" : s}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Sort By</label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-1.5 text-sm"
            >
              {SORT_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500 mb-1">Min Score: {minScore}</label>
            <input
              type="range"
              min={0}
              max={100}
              value={minScore}
              onChange={(e) => { setMinScore(Number(e.target.value)); setPage(1); }}
              className="w-32"
            />
          </div>
          <div className="ml-auto text-sm text-gray-500">
            {total} job{total !== 1 ? "s" : ""} found
          </div>
        </div>
      </div>

      {/* Job Cards */}
      {loading ? (
        <div className="text-center py-12 text-gray-500">Loading...</div>
      ) : jobs.length === 0 ? (
        <div className="text-center py-12">
          <Briefcase size={48} className="mx-auto text-gray-300 mb-4" />
          <p className="text-gray-500">No jobs found. Set up your profile and run the pipeline!</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {jobs.map((job, i) => (
            <JobCard key={`${job.url}-${i}`} job={job} />
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > 20 && (
        <div className="flex justify-center gap-2 mt-6">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-4 py-2 border border-gray-300 rounded-lg text-sm disabled:opacity-50"
          >
            Previous
          </button>
          <span className="px-4 py-2 text-sm text-gray-600">
            Page {page} of {Math.ceil(total / 20)}
          </span>
          <button
            onClick={() => setPage((p) => p + 1)}
            disabled={page * 20 >= total}
            className="px-4 py-2 border border-gray-300 rounded-lg text-sm disabled:opacity-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}

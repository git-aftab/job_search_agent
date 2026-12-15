"use client";

import { useEffect, useState, useRef } from "react";
import { triggerRun, fetchRunStatus, fetchSettings, type PipelineStatus, type Settings } from "@/lib/api";
import { Play, Loader2, CheckCircle, AlertTriangle, Bell, BellOff, Cpu, SlidersHorizontal } from "lucide-react";

export default function SettingsPage() {
  const [status, setStatus] = useState<PipelineStatus>({ running: false, logs: [], last_run_at: null });
  const [settings, setSettings] = useState<Settings | null>(null);
  const [triggering, setTriggering] = useState(false);
  const logsEndRef = useRef<HTMLDivElement>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    fetchSettings().then(setSettings).catch(() => {});
    fetchRunStatus().then(setStatus).catch(() => {});
  }, []);

  useEffect(() => {
    if (status.running) {
      pollRef.current = setInterval(async () => {
        try {
          const s = await fetchRunStatus();
          setStatus(s);
          if (!s.running && pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
          }
        } catch {}
      }, 2000);
    }
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [status.running]);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [status.logs]);

  async function handleRun() {
    setTriggering(true);
    try {
      await triggerRun();
      const s = await fetchRunStatus();
      setStatus(s);
    } catch (err: any) {
      alert(err.message || "Failed to start pipeline");
    }
    setTriggering(false);
  }

  return (
    <div className="max-w-2xl">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Settings & Pipeline</h2>
        <p className="text-gray-500 mt-1">Run the job pipeline and view configuration</p>
      </div>

      <div className="space-y-6">
        {/* Pipeline Controls */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Play size={16} />
            Pipeline
          </h3>

          <div className="flex items-center gap-4 mb-4">
            <button
              onClick={handleRun}
              disabled={status.running || triggering}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-green-600 text-white font-medium rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
            >
              {status.running ? (
                <Loader2 size={16} className="animate-spin" />
              ) : (
                <Play size={16} />
              )}
              {status.running ? "Running..." : "Run Pipeline"}
            </button>

            <div className="flex items-center gap-2 text-sm">
              {status.running ? (
                <span className="inline-flex items-center gap-1.5 text-amber-600">
                  <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
                  In progress
                </span>
              ) : status.last_run_at ? (
                <span className="inline-flex items-center gap-1.5 text-green-600">
                  <CheckCircle size={14} />
                  Last run: {new Date(status.last_run_at).toLocaleString()}
                </span>
              ) : (
                <span className="text-gray-400">Never run</span>
              )}
            </div>
          </div>

          {/* Log Panel */}
          <div className="bg-gray-900 rounded-lg p-4 max-h-64 overflow-y-auto font-mono text-xs">
            {status.logs.length === 0 ? (
              <p className="text-gray-500">No logs yet. Run the pipeline to see output.</p>
            ) : (
              status.logs.map((line, i) => (
                <div key={i} className={`py-0.5 ${line.includes("ERROR") || line.includes("❌") ? "text-red-400" : line.includes("✅") || line.includes("Done") ? "text-green-400" : "text-gray-300"}`}>
                  {line}
                </div>
              ))
            )}
            <div ref={logsEndRef} />
          </div>
        </div>

        {/* Configuration Display */}
        {settings && (
          <div className="bg-white rounded-xl border border-gray-200 p-5">
            <h3 className="text-sm font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <SlidersHorizontal size={16} />
              Configuration
            </h3>

            <div className="space-y-3">
              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600 flex items-center gap-2">
                  <Cpu size={14} />
                  LLM Provider
                </span>
                <span className="text-sm font-medium text-gray-900">{settings.llm_provider}</span>
              </div>

              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600 flex items-center gap-2">
                  <Cpu size={14} />
                  Model
                </span>
                <span className="text-sm font-medium text-gray-900">{settings.llm_model}</span>
              </div>

              <div className="flex items-center justify-between py-2 border-b border-gray-100">
                <span className="text-sm text-gray-600 flex items-center gap-2">
                  <SlidersHorizontal size={14} />
                  Min Score
                </span>
                <span className="text-sm font-medium text-gray-900">{settings.min_score}</span>
              </div>

              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-gray-600 flex items-center gap-2">
                  {settings.telegram_configured ? <Bell size={14} /> : <BellOff size={14} />}
                  Telegram Notifications
                </span>
                <span className={`text-sm font-medium ${settings.telegram_configured ? "text-green-600" : "text-gray-400"}`}>
                  {settings.telegram_configured ? "Configured" : "Not configured"}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Help */}
        <div className="bg-blue-50 rounded-xl border border-blue-100 p-5">
          <h3 className="text-sm font-semibold text-blue-900 mb-2 flex items-center gap-2">
            <AlertTriangle size={16} />
            How it works
          </h3>
          <ul className="text-sm text-blue-800 space-y-1.5 list-disc list-inside">
            <li>The pipeline scrapes jobs from 9 sources (RemoteOK, Remotive, Arbeitnow, The Muse, JSearch, Greenhouse, Lever, Ashby, Gmail)</li>
            <li>Jobs are deduplicated, filtered by your profile, scored by AI, and checked for authenticity</li>
            <li>High-scoring jobs are sent to Telegram (if configured)</li>
            <li>The pipeline is idempotent — safe to re-run without duplicate notifications</li>
          </ul>
        </div>
      </div>
    </div>
  );
}

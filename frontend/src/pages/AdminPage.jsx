import React, { useEffect, useState } from "react";
import StatusBanner from "../components/StatusBanner";
import { apiClient, extractApiError } from "../services/api";

export default function AdminPage() {
  const [stats, setStats] = useState(null);
  const [statusMsg, setStatusMsg] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadStats = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/admin/stats");
      setStats(res.data);
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handlePurge = async (endpoint, label) => {
    try {
      const res = await apiClient.post(endpoint);
      setStatusMsg({
        type: "success",
        text: `${label}: purged ${res.data.purged_count} record(s).`
      });
      await loadStats();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    }
  };

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <h1 className="text-2xl font-bold text-white">Administrator System Overview</h1>
      {statusMsg && <StatusBanner type={statusMsg.type} message={statusMsg.text} />}

      {loading ? (
        <p className="text-sm text-slate-400">Loading admin statistics...</p>
      ) : stats ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <p className="text-xs text-slate-400">Registered Users</p>
              <p className="mt-1 text-2xl font-bold text-white">{stats.total_users}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <p className="text-xs text-slate-400">Active Cameras</p>
              <p className="mt-1 text-2xl font-bold text-emerald-400">{stats.active_cameras}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <p className="text-xs text-slate-400">Total Detections</p>
              <p className="mt-1 text-2xl font-bold text-sky-400">{stats.total_detections}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900 p-4">
              <p className="text-xs text-slate-400">Open Alerts</p>
              <p className="mt-1 text-2xl font-bold text-amber-400">
                {stats.unacknowledged_alerts}
              </p>
            </div>
          </div>

          <section className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
            <h2 className="text-lg font-semibold text-white">Privacy & LPR Retention Controls</h2>
            <p className="text-sm text-slate-300">
              Optional License Plate Recognition:{" "}
              <strong>{stats.lpr_enabled ? "Enabled" : "Disabled (Default)"}</strong> | Retention
              Window: <strong>{stats.lpr_retention_hours}h</strong> | Stored Plate Records:{" "}
              <strong>{stats.records_with_plate_text}</strong>
            </p>
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() =>
                  handlePurge("/admin/retention/purge-expired", "Expired LPR Cleanup")
                }
                className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500"
              >
                Purge Expired Plates
              </button>
              <button
                type="button"
                onClick={() =>
                  handlePurge("/admin/retention/purge-all", "Full LPR Erasure")
                }
                className="rounded-lg border border-rose-700 px-4 py-2 text-sm font-medium text-rose-300 hover:bg-rose-950"
              >
                Purge All Stored Plates
              </button>
            </div>
          </section>
        </>
      ) : null}
    </main>
  );
}

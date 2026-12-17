import React, { useEffect, useState } from "react";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Title,
  Tooltip
} from "chart.js";
import { Bar } from "react-chartjs-2";
import StatusBanner from "../components/StatusBanner";
import { apiClient, extractApiError } from "../services/api";

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

export default function AnalyticsPage() {
  const today = new Date().toISOString().slice(0, 10);
  const weekAgo = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10);

  const [targetDate, setTargetDate] = useState(today);
  const [startDate, setStartDate] = useState(weekAgo);
  const [endDate, setEndDate] = useState(today);
  const [cameraKey, setCameraKey] = useState("");
  const [hourlyData, setHourlyData] = useState(null);
  const [heatmapData, setHeatmapData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchAnalytics = async () => {
    setLoading(true);
    setError("");
    const camParam = cameraKey.trim() ? `&camera_key=${encodeURIComponent(cameraKey.trim())}` : "";
    try {
      const [hrRes, hmRes] = await Promise.all([
        apiClient.get(`/analytics/hourly?target_date=${targetDate}${camParam}`),
        apiClient.get(
          `/analytics/heatmap?start_date=${startDate}&end_date=${endDate}${camParam}`
        )
      ]);
      setHourlyData(hrRes.data);
      setHeatmapData(hmRes.data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const handleDownloadReport = async () => {
    try {
      const camParam = cameraKey.trim() ? `&camera_key=${encodeURIComponent(cameraKey.trim())}` : "";
      const res = await apiClient.get(`/reports/daily?target_date=${targetDate}${camParam}`, {
        responseType: "blob"
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `traffic_report_${targetDate}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  const chartData = {
    labels: (hourlyData?.hourly || []).map((p) => p.label),
    datasets: [
      {
        label: "Vehicles / Hour",
        data: (hourlyData?.hourly || []).map((p) => p.total),
        backgroundColor: "rgba(16, 185, 129, 0.7)"
      }
    ]
  };

  const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const maxHeat = Math.max(1, heatmapData?.max_count || 1);

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-white">Traffic Analytics & Reports</h1>
        <button
          type="button"
          onClick={handleDownloadReport}
          className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500"
        >
          Download Daily Excel (.xlsx)
        </button>
      </div>

      <StatusBanner type="error" message={error} />

      <section className="flex flex-wrap items-end gap-4 rounded-xl border border-slate-800 bg-slate-900 p-4">
        <div>
          <label htmlFor="an-date" className="block text-xs text-slate-400">
            Hourly & Report Date
          </label>
          <input
            id="an-date"
            type="date"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            className="mt-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white"
          />
        </div>
        <div>
          <label htmlFor="hm-start" className="block text-xs text-slate-400">
            Heatmap Start
          </label>
          <input
            id="hm-start"
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="mt-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white"
          />
        </div>
        <div>
          <label htmlFor="hm-end" className="block text-xs text-slate-400">
            Heatmap End
          </label>
          <input
            id="hm-end"
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="mt-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white"
          />
        </div>
        <div>
          <label htmlFor="an-cam" className="block text-xs text-slate-400">
            Camera Filter (Optional)
          </label>
          <input
            id="an-cam"
            type="text"
            placeholder="All cameras"
            value={cameraKey}
            onChange={(e) => setCameraKey(e.target.value)}
            className="mt-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-sm text-white"
          />
        </div>
        <button
          type="button"
          onClick={fetchAnalytics}
          className="rounded-lg bg-sky-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-sky-500"
        >
          Apply Filters
        </button>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="mb-4 text-lg font-semibold text-white">
          Hourly Traffic ({hourlyData?.total_vehicles ?? 0} total)
        </h2>
        {loading ? (
          <p className="text-sm text-slate-400">Loading chart...</p>
        ) : (
          <div className="h-72">
            <Bar
              data={chartData}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { labels: { color: "#cbd5e1" } } },
                scales: {
                  x: { ticks: { color: "#94a3b8" } },
                  y: { ticks: { color: "#94a3b8" }, beginAtZero: true }
                }
              }}
            />
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="mb-4 text-lg font-semibold text-white">Traffic Heatmap (Day x Hour UTC)</h2>
        {heatmapData ? (
          <div className="overflow-x-auto space-y-1">
            {days.map((day) => {
              const rowCells = heatmapData.cells.filter((c) => c.day === day);
              return (
                <div key={day} className="flex items-center gap-1">
                  <span className="w-10 text-xs text-slate-400">{day}</span>
                  {rowCells.map((cell) => {
                    const alpha = cell.count === 0 ? 0.08 : 0.2 + 0.8 * (cell.count / maxHeat);
                    return (
                      <div
                        key={`${day}-${cell.hour}`}
                        title={`${day} ${cell.hour}:00 UTC - ${cell.count} vehicles`}
                        aria-label={`${day} ${cell.hour}:00 UTC ${cell.count} vehicles`}
                        className="h-6 w-6 rounded-sm text-[10px] flex items-center justify-center text-white"
                        style={{ backgroundColor: `rgba(16, 185, 129, ${alpha.toFixed(2)})` }}
                      >
                        {cell.count > 0 ? cell.count : ""}
                      </div>
                    );
                  })}
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-sm text-slate-400">No heatmap data available.</p>
        )}
      </section>
    </main>
  );
}

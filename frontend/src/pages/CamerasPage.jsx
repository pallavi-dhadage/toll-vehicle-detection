import React, { useEffect, useRef, useState } from "react";
import StatusBanner from "../components/StatusBanner";
import { apiClient, buildWsUrl, extractApiError } from "../services/api";

export default function CamerasPage() {
  const [cameras, setCameras] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [selectedStats, setSelectedStats] = useState(null);
  const [liveFrame, setLiveFrame] = useState(null);
  const [activeWsCam, setActiveWsCam] = useState("");
  const [statusMsg, setStatusMsg] = useState(null);
  const [loading, setLoading] = useState(true);
  const wsRef = useRef(null);

  const [form, setForm] = useState({
    camera_key: "",
    name: "",
    stream_url: "",
    location: "Toll Lane 1",
    angle: "front",
    alert_threshold_per_hour: 100,
    authorization_confirmed: false
  });

  const loadAll = async () => {
    setLoading(true);
    try {
      const [camRes, alertRes] = await Promise.all([
        apiClient.get("/streams"),
        apiClient.get("/alerts")
      ]);
      setCameras(camRes.data.cameras || []);
      setAlerts(alertRes.data.alerts || []);
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  const handleAddCamera = async (e) => {
    e.preventDefault();
    setStatusMsg(null);
    try {
      await apiClient.post("/streams", {
        ...form,
        alert_threshold_per_hour: Number(form.alert_threshold_per_hour)
      });
      setStatusMsg({ type: "success", text: `Camera '${form.camera_key}' added.` });
      setForm({
        camera_key: "",
        name: "",
        stream_url: "",
        location: "Toll Lane 1",
        angle: "front",
        alert_threshold_per_hour: 100,
        authorization_confirmed: false
      });
      await loadAll();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    }
  };

  const handleDeleteCamera = async (cameraKey) => {
    try {
      await apiClient.delete(`/streams/${encodeURIComponent(cameraKey)}`);
      if (activeWsCam === cameraKey && wsRef.current) {
        wsRef.current.close();
        setActiveWsCam("");
        setLiveFrame(null);
      }
      await loadAll();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    }
  };

  const handleThresholdUpdate = async (cameraKey, currentThreshold) => {
    const nextVal = window.prompt(
      `New hourly alert threshold for ${cameraKey}:`,
      String(currentThreshold)
    );
    if (!nextVal) return;
    const parsed = Number(nextVal);
    if (!Number.isInteger(parsed) || parsed < 1) return;
    try {
      await apiClient.patch(`/streams/${encodeURIComponent(cameraKey)}`, {
        alert_threshold_per_hour: parsed
      });
      await loadAll();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    }
  };

  const connectLivePreview = async (cameraKey) => {
    if (wsRef.current) wsRef.current.close();
    const token = localStorage.getItem("toll_access_token");
    if (!token) return;

    try {
      const statsRes = await apiClient.get(`/analytics/cameras/${encodeURIComponent(cameraKey)}`);
      setSelectedStats(statsRes.data);
    } catch {
      setSelectedStats(null);
    }

    const ws = new WebSocket(buildWsUrl(cameraKey, token));
    wsRef.current = ws;
    setActiveWsCam(cameraKey);
    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      if (payload.type === "frame") {
        setLiveFrame(payload);
      }
    };
    ws.onerror = () => {
      setStatusMsg({ type: "error", text: `WebSocket error for camera '${cameraKey}'.` });
    };
  };

  const handleAckAlert = async (alertId) => {
    try {
      await apiClient.post(`/alerts/${alertId}/acknowledge`);
      await loadAll();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    }
  };

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-6">
      <h1 className="text-2xl font-bold text-white">Authorized Cameras & Live Previews</h1>
      {statusMsg && <StatusBanner type={statusMsg.type} message={statusMsg.text} />}

      <section className="grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleAddCamera}
          className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3"
        >
          <h2 className="text-lg font-semibold text-white">Register Authorized Camera</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="cam-key" className="block text-xs text-slate-400">
                Camera Key
              </label>
              <input
                id="cam-key"
                required
                placeholder="lane-1-front"
                value={form.camera_key}
                onChange={(e) => setForm({ ...form, camera_key: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label htmlFor="cam-name" className="block text-xs text-slate-400">
                Display Name
              </label>
              <input
                id="cam-name"
                required
                placeholder="Plaza Lane 1 North"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div>
            <label htmlFor="cam-url" className="block text-xs text-slate-400">
              RTSP / HTTP Stream URL
            </label>
            <input
              id="cam-url"
              required
              placeholder="rtsp://10.0.0.25:554/stream1"
              value={form.stream_url}
              onChange={(e) => setForm({ ...form, stream_url: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="cam-loc" className="block text-xs text-slate-400">
                Location
              </label>
              <input
                id="cam-loc"
                value={form.location}
                onChange={(e) => setForm({ ...form, location: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label htmlFor="cam-angle" className="block text-xs text-slate-400">
                Angle
              </label>
              <select
                id="cam-angle"
                value={form.angle}
                onChange={(e) => setForm({ ...form, angle: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="front">Front</option>
                <option value="side">Side</option>
                <option value="overhead">Overhead</option>
                <option value="rear">Rear</option>
              </select>
            </div>
            <div>
              <label htmlFor="cam-thresh" className="block text-xs text-slate-400">
                Hourly Alert Threshold
              </label>
              <input
                id="cam-thresh"
                type="number"
                min={1}
                value={form.alert_threshold_per_hour}
                onChange={(e) =>
                  setForm({ ...form, alert_threshold_per_hour: e.target.value })
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>

          <label className="flex items-start gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.authorization_confirmed}
              onChange={(e) =>
                setForm({ ...form, authorization_confirmed: e.target.checked })
              }
              className="mt-0.5"
            />
            <span>
              I confirm this camera feed is authorized for monitoring in compliance with site
              policies and applicable law.
            </span>
          </label>

          <button
            type="submit"
            className="w-full rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500"
          >
            Add Camera Feed
          </button>
        </form>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-3">
          <h2 className="text-lg font-semibold text-white">
            Live Detection Preview {activeWsCam ? `(${activeWsCam})` : ""}
          </h2>
          {liveFrame?.annotated_image_base64 ? (
            <img
              src={`data:image/jpeg;base64,${liveFrame.annotated_image_base64}`}
              alt={`Live annotated preview for ${activeWsCam}`}
              className="max-h-64 w-full rounded-lg border border-slate-800 object-contain"
            />
          ) : (
            <div className="flex h-48 items-center justify-center rounded-lg border border-dashed border-slate-700 text-sm text-slate-400">
              Select &ldquo;Watch Live&rdquo; on a camera to open an authenticated WebSocket stream.
            </div>
          )}
          {selectedStats && (
            <div className="rounded-lg bg-slate-950 p-3 text-xs text-slate-300">
              Total Detections: <strong>{selectedStats.total_detections}</strong> | Current Hour:{" "}
              <strong>{selectedStats.current_hour_count}</strong> /{" "}
              {selectedStats.alert_threshold_per_hour}
            </div>
          )}
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="mb-3 text-lg font-semibold text-white">Configured Cameras</h2>
        {loading ? (
          <p className="text-sm text-slate-400">Loading cameras...</p>
        ) : cameras.length === 0 ? (
          <p className="text-sm text-slate-400">No cameras configured yet.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {cameras.map((cam) => (
              <div
                key={cam.camera_key}
                className="flex flex-col justify-between rounded-lg border border-slate-800 bg-slate-950 p-4"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <h3 className="font-semibold text-white">{cam.name}</h3>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-xs text-emerald-300">
                      {cam.angle}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">
                    Key: {cam.camera_key} | Location: {cam.location} | Threshold:{" "}
                    {cam.alert_threshold_per_hour}/hr
                  </p>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => connectLivePreview(cam.camera_key)}
                    className="rounded bg-sky-600 px-3 py-1 text-xs font-medium text-white hover:bg-sky-500"
                  >
                    Watch Live
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      handleThresholdUpdate(cam.camera_key, cam.alert_threshold_per_hour)
                    }
                    className="rounded border border-slate-700 px-3 py-1 text-xs text-slate-200 hover:bg-slate-800"
                  >
                    Edit Threshold
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteCamera(cam.camera_key)}
                    className="rounded border border-rose-800 px-3 py-1 text-xs text-rose-300 hover:bg-rose-950"
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <h2 className="mb-3 text-lg font-semibold text-white">Threshold Alerts</h2>
        {alerts.length === 0 ? (
          <p className="text-sm text-slate-400">No threshold alerts triggered.</p>
        ) : (
          <ul className="space-y-2">
            {alerts.map((a) => (
              <li
                key={a.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950 px-4 py-2 text-sm"
              >
                <span>
                  <strong className="text-amber-300">{a.camera_key}</strong> ({a.hour_bucket}):{" "}
                  {a.vehicle_count} vehicles (threshold {a.threshold})
                </span>
                {a.acknowledged ? (
                  <span className="text-xs text-slate-500">Acknowledged</span>
                ) : (
                  <button
                    type="button"
                    onClick={() => handleAckAlert(a.id)}
                    className="rounded bg-amber-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-amber-500"
                  >
                    Acknowledge
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}

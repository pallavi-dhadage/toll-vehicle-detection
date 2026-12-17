import React, { useEffect, useRef, useState } from "react";
import StatusBanner from "../components/StatusBanner";
import { apiClient, extractApiError } from "../services/api";

export default function DashboardPage() {
  const [uploadMode, setUploadMode] = useState("image");
  const [cameraKey, setCameraKey] = useState("");
  const [progress, setProgress] = useState(0);
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);
  const [previewResult, setPreviewResult] = useState(null);
  const [batchResult, setBatchResult] = useState(null);
  const [recent, setRecent] = useState([]);
  const [loadingRecent, setLoadingRecent] = useState(true);
  const [webcamActive, setWebcamActive] = useState(false);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const loadRecent = async () => {
    setLoadingRecent(true);
    try {
      const res = await apiClient.get("/detections/recent?limit=25");
      setRecent(res.data.items || []);
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    } finally {
      setLoadingRecent(false);
    }
  };

  useEffect(() => {
    loadRecent();
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
      }
    };
  }, []);

  const handleUpload = async (e) => {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;
    setBusy(true);
    setProgress(0);
    setStatusMsg(null);
    setPreviewResult(null);
    setBatchResult(null);

    const formData = new FormData();
    let endpoint = "/detections/image";
    if (uploadMode === "image") {
      formData.append("file", files[0]);
    } else if (uploadMode === "batch") {
      endpoint = "/detections/batch";
      files.forEach((f) => formData.append("files", f));
    } else {
      endpoint = "/detections/zip";
      formData.append("file", files[0]);
    }

    const params = cameraKey.trim() ? `?camera_key=${encodeURIComponent(cameraKey.trim())}` : "";

    try {
      const res = await apiClient.post(`${endpoint}${params}`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) {
            setProgress(Math.round((evt.loaded * 100) / evt.total));
          }
        }
      });
      if (uploadMode === "image") {
        setPreviewResult(res.data);
        setStatusMsg({
          type: "success",
          text: `Detected ${res.data.total_detected} vehicle(s) in ${res.data.source_filename}.`
        });
      } else {
        setBatchResult(res.data);
        setStatusMsg({
          type: "success",
          text: `Processed ${res.data.processed_count} file(s), ${res.data.total_vehicles} vehicle(s) detected.`
        });
      }
      await loadRecent();
    } catch (err) {
      setStatusMsg({ type: "error", text: extractApiError(err) });
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  };

  const toggleWebcam = async () => {
    if (webcamActive) {
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      setWebcamActive(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
      setWebcamActive(true);
    } catch {
      setStatusMsg({
        type: "error",
        text: "Unable to access local browser webcam. Check permissions."
      });
    }
  };

  const captureWebcamSnapshot = async () => {
    if (!videoRef.current) return;
    const canvas = document.createElement("canvas");
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    canvas.getContext("2d").drawImage(videoRef.current, 0, 0);
    canvas.toBlob(async (blob) => {
      if (!blob) return;
      const formData = new FormData();
      formData.append("file", blob, "webcam_snapshot.jpg");
      setBusy(true);
      try {
        const res = await apiClient.post("/detections/image?source_type=webcam", formData);
        setPreviewResult(res.data);
        setStatusMsg({
          type: "success",
          text: `Webcam snapshot: ${res.data.total_detected} vehicle(s) detected.`
        });
        await loadRecent();
      } catch (err) {
        setStatusMsg({ type: "error", text: extractApiError(err) });
      } finally {
        setBusy(false);
      }
    }, "image/jpeg");
  };

  return (
    <main className="mx-auto max-w-7xl space-y-6 px-4 py-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Vehicle Detection & Uploads</h1>
          <p className="text-sm text-slate-400">
            Upload single images, batches, ZIP archives, or capture from an authorized local webcam.
          </p>
        </div>
      </div>

      {statusMsg && <StatusBanner type={statusMsg.type} message={statusMsg.text} />}

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4">
          <h2 className="text-lg font-semibold text-white">Upload Media</h2>
          <div className="flex flex-wrap gap-2" role="group" aria-label="Upload mode">
            {["image", "batch", "zip"].map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setUploadMode(mode)}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium capitalize ${
                  uploadMode === mode
                    ? "bg-emerald-600 text-white"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {mode === "zip" ? "ZIP Archive" : `${mode} Upload`}
              </button>
            ))}
          </div>

          <div>
            <label htmlFor="cam-key-opt" className="block text-xs text-slate-400">
              Optional Camera Key (links counts to a lane/camera)
            </label>
            <input
              id="cam-key-opt"
              type="text"
              placeholder="e.g. lane-1-front"
              value={cameraKey}
              onChange={(e) => setCameraKey(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>

          <div>
            <label htmlFor="file-upload" className="block text-sm font-medium text-slate-300">
              {uploadMode === "zip"
                ? "Select .zip archive of images"
                : uploadMode === "batch"
                ? "Select multiple images (.jpg, .png, .webp)"
                : "Select an image (.jpg, .png, .webp)"}
            </label>
            <input
              id="file-upload"
              type="file"
              disabled={busy}
              multiple={uploadMode === "batch"}
              accept={uploadMode === "zip" ? ".zip" : "image/*"}
              onChange={handleUpload}
              className="mt-2 block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-emerald-600 file:px-4 file:py-2 file:text-sm file:font-medium file:text-white hover:file:bg-emerald-500"
            />
          </div>

          {busy && (
            <div className="space-y-1">
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full bg-emerald-500 transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="text-xs text-slate-400">Uploading & running inference ({progress}%)...</p>
            </div>
          )}

          {batchResult && (
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 text-xs text-slate-300 space-y-1">
              <p>
                Processed: <strong>{batchResult.processed_count}</strong> | Failed/Skipped:{" "}
                <strong>{batchResult.failed_count}</strong> | Total Vehicles:{" "}
                <strong>{batchResult.total_vehicles}</strong>
              </p>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Local Browser Webcam (Optional)</h2>
            <button
              type="button"
              onClick={toggleWebcam}
              className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800"
            >
              {webcamActive ? "Stop Webcam" : "Start Webcam"}
            </button>
          </div>
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            className={`w-full rounded-lg bg-slate-950 ${webcamActive ? "block max-h-56" : "hidden"}`}
          />
          {webcamActive && (
            <button
              type="button"
              disabled={busy}
              onClick={captureWebcamSnapshot}
              className="w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50"
            >
              Capture & Detect Snapshot
            </button>
          )}
          {previewResult?.annotated_image_base64 && (
            <div>
              <h3 className="mb-2 text-sm font-medium text-slate-300">Annotated Detection Preview</h3>
              <img
                src={`data:image/jpeg;base64,${previewResult.annotated_image_base64}`}
                alt="Annotated vehicle detection preview"
                className="max-h-64 w-full rounded-lg border border-slate-800 object-contain"
              />
              <div className="mt-2 flex flex-wrap gap-2">
                {Object.entries(previewResult.counts_by_class || {}).map(([cls, count]) => (
                  <span
                    key={cls}
                    className="rounded bg-slate-800 px-2.5 py-1 text-xs font-medium text-emerald-300"
                  >
                    {cls}: {count}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>

      <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white">Recent Detections</h2>
          <button
            type="button"
            onClick={loadRecent}
            className="rounded-md border border-slate-700 px-3 py-1 text-xs text-slate-300 hover:bg-slate-800"
          >
            Refresh
          </button>
        </div>
        {loadingRecent ? (
          <p className="text-sm text-slate-400">Loading recent detections...</p>
        ) : recent.length === 0 ? (
          <p className="text-sm text-slate-400">No detections recorded yet. Upload an image above.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Time (UTC)</th>
                  <th className="py-2 pr-4">Class</th>
                  <th className="py-2 pr-4">Confidence</th>
                  <th className="py-2 pr-4">Camera</th>
                  <th className="py-2 pr-4">Source</th>
                  <th className="py-2">Track ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 text-slate-300">
                {recent.map((row) => (
                  <tr key={row.id}>
                    <td className="py-2 pr-4 text-xs">
                      {new Date(row.detected_at).toLocaleString()}
                    </td>
                    <td className="py-2 pr-4 font-medium capitalize text-emerald-300">
                      {row.vehicle_class}
                    </td>
                    <td className="py-2 pr-4">{(row.confidence * 100).toFixed(1)}%</td>
                    <td className="py-2 pr-4">{row.camera_key || "upload"}</td>
                    <td className="py-2 pr-4">{row.source_type}</td>
                    <td className="py-2">{row.track_id ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}

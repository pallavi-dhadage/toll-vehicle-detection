import React from "react";

const STYLES = {
  error: "border-rose-500/40 bg-rose-950/50 text-rose-200",
  success: "border-emerald-500/40 bg-emerald-950/50 text-emerald-200",
  info: "border-sky-500/40 bg-sky-950/50 text-sky-200",
  warning: "border-amber-500/40 bg-amber-950/50 text-amber-200"
};

export default function StatusBanner({ type = "info", message }) {
  if (!message) return null;
  const role = type === "error" || type === "warning" ? "alert" : "status";
  return (
    <div
      role={role}
      className={`rounded-lg border px-4 py-3 text-sm ${STYLES[type] || STYLES.info}`}
    >
      {message}
    </div>
  );
}

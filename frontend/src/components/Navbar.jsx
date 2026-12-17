import React from "react";
import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const location = useLocation();

  const navItems = [
    { to: "/", label: "Detection & Uploads" },
    { to: "/cameras", label: "Cameras & Alerts" },
    { to: "/analytics", label: "Analytics & Reports" }
  ];
  if (user?.role === "admin") {
    navItems.push({ to: "/admin", label: "Admin" });
  }

  return (
    <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3">
        <Link to="/" className="text-lg font-semibold tracking-tight text-emerald-400">
          TollPlaza AI
        </Link>

        {user && (
          <nav aria-label="Main navigation" className="flex flex-wrap items-center gap-2">
            {navItems.map((item) => {
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    active
                      ? "bg-emerald-500/20 text-emerald-300"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
        )}

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <span className="rounded bg-slate-800 px-2.5 py-1 text-xs text-slate-300">
                {user.username} ({user.role})
              </span>
              <button
                type="button"
                onClick={logout}
                className="rounded-md border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 focus:outline-none focus:ring-2 focus:ring-emerald-400"
              >
                Sign out
              </button>
            </>
          ) : (
            <Link
              to="/login"
              className="rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
            >
              Sign in
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}

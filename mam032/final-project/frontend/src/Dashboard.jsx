import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import {
  AlertIcon,
  CheckCircleIcon,
  ClockIcon,
  InboxIcon,
  UsersIcon,
  WrenchIcon,
} from "./icons.jsx";

const StatCard = ({ label, value, tone, icon }) => (
  <div className={`stat-card ${tone || ""}`}>
    <span className="stat-icon">{icon}</span>
    <div>
      <span className="stat-value">{value}</span>
      <span className="stat-label">{label}</span>
    </div>
  </div>
);

const BarList = ({ title, data, total }) => {
  const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1]);
  return (
    <div className="panel">
      <h3 className="panel-title">{title}</h3>
      {entries.length === 0 && <p className="muted small">No data yet.</p>}
      <ul className="bar-list">
        {entries.map(([key, value]) => {
          const percent = total ? Math.round((value / total) * 100) : 0;
          return (
            <li key={key}>
              <span className="bar-label">{key}</span>
              <span className="bar-track">
                <span className="bar-fill" style={{ width: `${Math.max(percent, 4)}%` }} />
              </span>
              <span className="bar-value">{value}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
};

export default function Dashboard({ refreshKey = 0 }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .stats()
      .then(setStats)
      .catch((err) => setError(err.message));
  }, [refreshKey]);

  if (error) return <div className="alert warning">{error}</div>;
  if (!stats) return <p className="muted pad">Loading dashboard...</p>;

  return (
    <div className="stack">
      <div className="hero-strip">
        <div>
          <h2>Campus at a glance</h2>
          <p className="muted small">
            Live numbers from every report submitted through the platform.
          </p>
        </div>
        <div className="hero-strip-value">
          <span>{stats.total}</span>
          <small>total reports</small>
        </div>
      </div>

      <div className="stat-grid">
        <StatCard label="Open" value={stats.open} tone="tone-blue" icon={<InboxIcon />} />
        <StatCard label="In progress" value={stats.in_progress} tone="tone-amber" icon={<WrenchIcon />} />
        <StatCard label="Resolved" value={stats.resolved} tone="tone-green" icon={<CheckCircleIcon />} />
        <StatCard label="Urgent" value={stats.urgent} tone="tone-red" icon={<AlertIcon />} />
        <StatCard label="Students" value={stats.users} tone="tone-violet" icon={<UsersIcon />} />
        <StatCard
          label="Avg. fix time"
          value={stats.avg_resolution_hours != null ? `${stats.avg_resolution_hours} h` : "—"}
          tone="tone-slate"
          icon={<ClockIcon />}
        />
      </div>

      <div className="grid-two">
        <BarList title="By category" data={stats.by_category} total={stats.total} />
        <BarList title="By priority" data={stats.by_priority} total={stats.total} />
      </div>
    </div>
  );
}

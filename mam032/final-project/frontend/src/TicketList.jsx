import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import { CalendarIcon, ClockIcon, PinIcon } from "./icons.jsx";

const STATUS_LABEL = {
  open: "Open",
  in_progress: "In progress",
  resolved: "Resolved",
};

const formatDate = (value) =>
  value
    ? new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
    : "—";

function StatusChip({ status }) {
  return <span className={`chip status-${status}`}>{STATUS_LABEL[status] || status}</span>;
}

function TicketCard({ ticket, canManage, onChanged }) {
  const [open, setOpen] = useState(false);
  const [detail, setDetail] = useState(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (next && !detail) {
      try {
        setDetail(await api.getTicket(ticket.id));
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const changeStatus = async (status) => {
    setSaving(true);
    setError("");
    try {
      const updated = await api.updateStatus(ticket.id, { status, note });
      setDetail((prev) => (prev ? { ...prev, ...updated } : updated));
      setNote("");
      onChanged?.(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <article className={`ticket ${ticket.status}`}>
      <div className="ticket-top">
        <div className="ticket-id">#{ticket.id}</div>
        <div className="ticket-main">
          <h3>{ticket.title}</h3>
          <div className="ticket-tags">
            <span className={`prio ${ticket.priority}`}>
              {(ticket.priority || "medium").toUpperCase()}
            </span>
            <StatusChip status={ticket.status} />
            <span className="tag">{ticket.main_category}</span>
            <span className="tag ghost">{ticket.sub_category}</span>
            {typeof ticket.similarity === "number" && (
              <span className="tag accent">
                {Math.round(ticket.similarity * 100)}% match
              </span>
            )}
          </div>
        </div>
        <button type="button" className="btn-ghost small" onClick={toggle}>
          {open ? "Hide" : "Details"}
        </button>
      </div>

      <p className="ticket-summary">{ticket.summary || ticket.description}</p>

      <div className="ticket-meta">
        <span className="meta-line">
          <PinIcon /> {ticket.campus}
          {ticket.apartment ? ` · ${ticket.apartment}` : ""}
          {ticket.building_no ? ` · Block ${ticket.building_no}` : ""}
          {ticket.room ? ` · ${ticket.room}` : ""}
        </span>
        <span className="meta-line">
          <CalendarIcon /> {formatDate(ticket.created_at)}
        </span>
        {ticket.status !== "resolved" && (
          <span className="eta meta-line">
            <ClockIcon width={14} height={14} /> Expected within {ticket.eta_days} day{ticket.eta_days > 1 ? "s" : ""}
          </span>
        )}
        {ticket.status === "resolved" && ticket.resolved_at && (
          <span className="eta done meta-line">✓ Fixed {formatDate(ticket.resolved_at)}</span>
        )}
        {canManage && ticket.reporter_name && (
          <span className="meta-line">{ticket.reporter_name}</span>
        )}
      </div>

      {open && (
        <div className="ticket-detail">
          <p className="detail-label">Full description</p>
          <p className="detail-text">{ticket.description}</p>

          <p className="detail-label">Timeline</p>
          <ol className="timeline">
            {(detail?.events || []).map((event) => (
              <li key={event.id}>
                <span className={`dot status-${event.status}`} />
                <div>
                  <strong>{STATUS_LABEL[event.status] || event.status}</strong>
                  <span className="muted small"> · {formatDate(event.created_at)}</span>
                  <p>{event.note}</p>
                </div>
              </li>
            ))}
            {detail && (detail.events || []).length === 0 && (
              <li className="muted small">No activity yet.</li>
            )}
          </ol>

          {canManage && (
            <div className="admin-actions">
              <input
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Note for the reporter (optional)"
              />
              <div className="admin-buttons">
                <button
                  type="button"
                  className="btn-soft"
                  disabled={saving || ticket.status === "in_progress"}
                  onClick={() => changeStatus("in_progress")}
                >
                  Start work
                </button>
                <button
                  type="button"
                  className="btn-primary small"
                  disabled={saving || ticket.status === "resolved"}
                  onClick={() => changeStatus("resolved")}
                >
                  Mark resolved
                </button>
                <button
                  type="button"
                  className="btn-ghost small"
                  disabled={saving || ticket.status === "open"}
                  onClick={() => changeStatus("open")}
                >
                  Reopen
                </button>
              </div>
            </div>
          )}

          {error && <div className="alert warning small">{error}</div>}
        </div>
      )}
    </article>
  );
}

export default function TicketList({ canManage = false, refreshKey = 0 }) {
  const [tickets, setTickets] = useState([]);
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchMode, setSearchMode] = useState("semantic");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [meta, setMeta] = useState({ mode: "all", count: null });

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.listTickets({ status, priority, category });
      setTickets(Array.isArray(data) ? data : []);
      setMeta({ mode: "all", count: null });
    } catch (err) {
      setError(err.message);
      setTickets([]);
    } finally {
      setLoading(false);
    }
  }, [status, priority, category]);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  const runSearch = async (event) => {
    event?.preventDefault();
    const query = searchQuery.trim();
    if (!query) {
      load();
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await api.searchTickets(query, searchMode);
      setTickets(data?.items || []);
      setMeta({ mode: data?.mode || searchMode, count: data?.count ?? 0 });
    } catch (err) {
      setError(err.message);
      setTickets([]);
    } finally {
      setLoading(false);
    }
  };

  const reset = () => {
    setSearchQuery("");
    setStatus("");
    setPriority("");
    setCategory("");
    setTimeout(load, 0);
  };

  const onChanged = (updated) => {
    setTickets((prev) =>
      prev.map((item) => (item.id === updated.id ? { ...item, ...updated } : item))
    );
  };

  return (
    <div className="stack">
      <div className="panel">
        <div className="panel-head">
          <div>
            <h2>{canManage ? "All reports" : "My reports"}</h2>
            <p className="muted small">
              {canManage
                ? "Every report from every student, with full control over status."
                : "Only you and the maintenance team can see these reports."}
            </p>
          </div>
          <span className="count-pill">{tickets.length} shown</span>
        </div>

        <form className="toolbar" onSubmit={runSearch}>
          <input
            className="grow"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by meaning: “light”, “leaking pipe”, “wifi slow”..."
          />
          <select value={searchMode} onChange={(e) => setSearchMode(e.target.value)}>
            <option value="semantic">AI semantic</option>
            <option value="keyword">Keyword</option>
          </select>
          <button type="submit" className="btn-primary small" disabled={loading}>
            Search
          </button>
          <button type="button" className="btn-ghost small" onClick={reset} disabled={loading}>
            Reset
          </button>
        </form>

        <div className="filters">
          {[
            { value: "", label: "All" },
            { value: "open", label: "Open" },
            { value: "in_progress", label: "In progress" },
            { value: "resolved", label: "Resolved" },
          ].map((option) => (
            <button
              key={option.value || "all"}
              type="button"
              className={`filter-chip ${status === option.value ? "active" : ""}`}
              onClick={() => setStatus(option.value)}
            >
              {option.label}
            </button>
          ))}

          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="">Any priority</option>
            <option value="urgent">Urgent</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>

          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">Any category</option>
            <option value="Electrical">Electrical</option>
            <option value="Network">Network</option>
            <option value="Plumbing">Plumbing</option>
            <option value="Furniture">Furniture</option>
            <option value="Sanitation">Sanitation</option>
            <option value="Building">Building</option>
            <option value="Classroom Equipment">Classroom Equipment</option>
            <option value="Other">Other</option>
          </select>
        </div>
      </div>

      {error && <div className="alert warning">{error}</div>}

      {!loading && meta.mode !== "all" && (
        <p className="result-meta">
          {meta.count === 0
            ? `No reports matched “${searchQuery}”.`
            : `${meta.count} result${meta.count === 1 ? "" : "s"} · ${
                meta.mode === "semantic" ? "semantic similarity" : "keyword match"
              }`}
        </p>
      )}

      {loading && <p className="muted pad">Loading reports...</p>}

      {!loading && tickets.length === 0 && (
        <div className="empty">
          <span>🗂</span>
          <p>{canManage ? "No reports match these filters." : "You have not reported anything yet."}</p>
        </div>
      )}

      {!loading &&
        tickets.map((ticket) => (
          <TicketCard
            key={ticket.id}
            ticket={ticket}
            canManage={canManage}
            onChanged={onChanged}
          />
        ))}
    </div>
  );
}

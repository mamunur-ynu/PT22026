import React, { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { BellIcon } from "./icons.jsx";

const timeAgo = (value) => {
  const then = new Date(value).getTime();
  const minutes = Math.max(1, Math.round((Date.now() - then) / 60000));
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  return days === 1 ? "yesterday" : `${days} d ago`;
};

export default function NotificationBell() {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState([]);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(false);
  const boxRef = useRef(null);

  const refreshCount = useCallback(async () => {
    try {
      const data = await api.unreadCount();
      setUnread(data.unread || 0);
    } catch {
      /* ignore, the bell is not critical */
    }
  }, []);

  const loadList = useCallback(async () => {
    setLoading(true);
    try {
      setItems(await api.notifications());
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshCount();
    const timer = setInterval(refreshCount, 30000);
    return () => clearInterval(timer);
  }, [refreshCount]);

  useEffect(() => {
    if (!open) return;
    loadList();
  }, [open, loadList]);

  useEffect(() => {
    const onClickOutside = (event) => {
      if (boxRef.current && !boxRef.current.contains(event.target)) setOpen(false);
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  const openPanel = () => setOpen((value) => !value);

  const markOne = async (item) => {
    if (item.is_read) return;
    try {
      await api.markRead(item.id);
      setItems((prev) =>
        prev.map((row) => (row.id === item.id ? { ...row, is_read: true } : row))
      );
      setUnread((value) => Math.max(0, value - 1));
    } catch {
      /* ignore */
    }
  };

  const markAll = async () => {
    try {
      await api.markAllRead();
      setItems((prev) => prev.map((row) => ({ ...row, is_read: true })));
      setUnread(0);
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="bell-wrap" ref={boxRef}>
      <button
        type="button"
        className="bell"
        onClick={openPanel}
        aria-label={`Notifications (${unread} unread)`}
      >
        <BellIcon className="bell-icon" />
        {unread > 0 && <span className="bell-badge">{unread > 9 ? "9+" : unread}</span>}
      </button>

      {open && (
        <div className="bell-panel">
          <div className="bell-head">
            <strong>Notifications</strong>
            {unread > 0 && (
              <button type="button" className="link" onClick={markAll}>
                Mark all read
              </button>
            )}
          </div>

          {loading && <p className="muted small pad">Loading...</p>}
          {!loading && items.length === 0 && (
            <p className="muted small pad">Nothing here yet.</p>
          )}

          <ul className="bell-list">
            {items.map((item) => (
              <li
                key={item.id}
                className={item.is_read ? "read" : "unread"}
                onClick={() => markOne(item)}
              >
                <div className="bell-item-head">
                  <strong>{item.title}</strong>
                  <span className="muted small">{timeAgo(item.created_at)}</span>
                </div>
                <p>{item.body}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

import React, { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./auth.jsx";
import Login from "./Login.jsx";
import ReportForm from "./ReportForm.jsx";
import TicketList from "./TicketList.jsx";
import Dashboard from "./Dashboard.jsx";
import Users from "./Users.jsx";
import NotificationBell from "./Notifications.jsx";

const initials = (name = "") =>
  name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");

function Shell() {
  const { user, booting, logout, isAdmin, isOwner } = useAuth();
  const [view, setView] = useState("reports");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    if (user) setView(isAdmin ? "dashboard" : "reports");
  }, [user, isAdmin]);

  if (booting) {
    return (
      <div className="boot">
        <span className="boot-dot" /> Loading FixMyCampus...
      </div>
    );
  }

  if (!user) {
    return (
      <div className="app-bg">
        <Login />
      </div>
    );
  }

  const navItems = isAdmin
    ? [
        { id: "dashboard", label: "Dashboard" },
        { id: "reports", label: "All reports" },
        ...(isOwner ? [{ id: "people", label: "People" }] : []),
      ]
    : [
        { id: "reports", label: "My reports" },
        { id: "new", label: "New report" },
      ];

  const bump = () => setRefreshKey((value) => value + 1);

  return (
    <div className="app-bg">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark">F</span>
            <span className="brand-name">
              Fix<span>My</span>Campus
            </span>
          </div>

          <nav className="nav">
            {navItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={view === item.id ? "nav-pill active" : "nav-pill"}
                onClick={() => setView(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div className="topbar-right">
            <NotificationBell />
            <div className="user-box">
              <span className="avatar">{initials(user.full_name)}</span>
              <div className="user-info">
                <strong>{user.full_name}</strong>
                <span className="muted small">
                  {isOwner ? "Administrator" : isAdmin ? "Maintenance" : "Student"}
                </span>
              </div>
              <button type="button" className="btn-ghost small" onClick={logout}>
                Log out
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="main">
        {view !== "dashboard" && (
          <div className="page-head">
            <h1>
              {view === "new"
                ? "Report an issue"
                : view === "people"
                ? "Accounts"
                : isAdmin
                ? "Maintenance queue"
                : `Hello, ${user.full_name.split(" ")[0]}`}
            </h1>
            <p className="muted">
              {view === "new"
                ? "Tell us what is broken. The AI sets the category, priority and expected fix time."
                : view === "people"
                ? "Every account registered on the platform."
                : isAdmin
                ? "Filter, search and update every report on campus."
                : "Follow your reports and get notified when something changes."}
            </p>
          </div>
        )}

        {view === "dashboard" && <Dashboard refreshKey={refreshKey} />}
        {view === "reports" && <TicketList canManage={isAdmin} refreshKey={refreshKey} />}
        {view === "people" && <Users />}
        {view === "new" && <ReportForm onSubmitted={bump} />}

        {!isAdmin && view === "reports" && (
          <button type="button" className="fab" onClick={() => setView("new")}>
            + New report
          </button>
        )}
      </main>

      <footer className="footer">
        FixMyCampus · React + FastAPI + sentence-transformers · Professional Training 2
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  );
}

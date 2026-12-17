import React, { useEffect, useState } from "react";
import { api } from "./api.js";
import { useAuth } from "./auth.jsx";

const ROLES = ["student", "staff", "admin"];

export default function Users() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);

  useEffect(() => {
    api
      .users()
      .then(setUsers)
      .catch((err) => setError(err.message));
  }, []);

  const changeRole = async (target, role) => {
    if (role === target.role) return;
    setBusyId(target.id);
    setError("");
    try {
      const updated = await api.setRole(target.id, role);
      setUsers((list) =>
        list.map((u) => (u.id === updated.id ? { ...u, role: updated.role } : u))
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  if (error && users.length === 0) return <div className="alert warning">{error}</div>;

  return (
    <div className="panel">
      <div className="panel-head">
        <div>
          <h2>People</h2>
          <p className="muted small">Everyone with an account on the platform.</p>
        </div>
        <span className="count-pill">{users.length} accounts</span>
      </div>

      {error && <div className="alert warning">{error}</div>}

      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Role</th>
              <th>Reports</th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id}>
                <td>{user.full_name}</td>
                <td className="muted">{user.email}</td>
                <td>
                  <span className={`chip role-${user.role}`}>{user.role}</span>
                  {me && me.id !== user.id && (
                    <select
                      className="role-select"
                      value={user.role}
                      disabled={busyId === user.id}
                      onChange={(e) => changeRole(user, e.target.value)}
                    >
                      {ROLES.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  )}
                </td>
                <td>{user.reports}</td>
              </tr>
            ))}
            {users.length === 0 && (
              <tr>
                <td colSpan={4} className="muted">
                  No accounts yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

import { useState } from "react";
import api from "../api/client";

export default function AuditLogPanel() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    setError("");
    try {
      setRows((await api.get("/audit-logs/")).data);
    } catch {
      setError("Could not load the audit log.");
    }
  }

  return (
    <section>
      <h2>Audit log</h2>
      <button onClick={load}>{rows ? "Refresh" : "Show log"}</button>
      {error && <p role="alert">{error}</p>}
      {rows && (
        <table style={{ margin: "1rem auto", fontSize: "0.8rem" }}>
          <thead>
            <tr><th>Time</th><th>User</th><th>Action</th><th>Address</th>
              <th>Record</th><th>Status</th></tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>{new Date(r.created_at).toLocaleString("en-PH")}</td>
                <td>{r.user}</td>
                <td>{r.action}</td>
                <td>{r.path}</td>
                <td>{r.object_id ?? "-"}</td>
                <td>{r.status || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
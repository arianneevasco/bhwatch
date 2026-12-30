import { useEffect, useState } from "react";
import api from "../api/client";

export default function ActivationReviewPanel() {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  async function load() {
    try {
      setRows((await api.get("/activations/")).data);
    } catch {
      setError("Could not load the requests.");
    }
  }

  useEffect(() => {
    api.get("/activations/")
      .then((response) => setRows(response.data))
      .catch(() => setError("Could not load the requests."));
  }, []);

  async function decide(row, action) {
    if (!window.confirm(`${action.toUpperCase()} the request of ${row.resident_name}?`)) return;
    setError("");
    try {
      await api.post(`/activations/${row.id}/${action}/`);
    } catch (err) {
      setError(err.response?.data?.detail?.toString() ?? "Could not save the decision.");
    }
    load();
  }

  return (
    <section>
      <h2>Activation requests</h2>
      <button onClick={load}>Refresh</button>
      {error && <p role="alert">{error}</p>}
      {rows.length === 0 && <p>No pending requests.</p>}
      {rows.map((r) => (
        <div key={r.id}>
          <p><strong>{r.resident_name}</strong> ({r.household}), born {r.birthdate}<br />
            {r.email}, sent {new Date(r.submitted_at).toLocaleString("en-PH")}</p>
          <p>
            <a href={`/api/activations/${r.id}/file/id/`}
              target="_blank" rel="noreferrer">View ID</a>{" | "}
            <a href={`/api/activations/${r.id}/file/certificate/`}
              target="_blank" rel="noreferrer">View birth certificate</a>
          </p>
          <button onClick={() => decide(r, "approve")}>Approve</button>{" "}
          <button onClick={() => decide(r, "reject")}>Reject</button>
        </div>
      ))}
    </section>
  );
}
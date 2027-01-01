import { useEffect, useState } from "react";
import api from "../api/client";

const WORDS = { submitted: "Submitted", under_review: "Under review",
  accepted: "Accepted", declined: "Declined", completed: "Completed" };
const ACTIONS = {
  submitted: [["under_review", "Start review"]],
  under_review: [["accepted", "Accept"], ["declined", "Decline"]],
  accepted: [["completed", "Mark completed"]],
};
const KINDS = [
  { url: "/concerns/", title: "Resident concerns", field: "description" },
  { url: "/visit-requests/", title: "Visit requests from residents", field: "reason" },
];

function RequestItem({ kind, item, onChanged }) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  async function move(status) {
    setError("");
    const data = { status };
    if (status === "declined" && reason) data.decline_reason = reason;
    try {
      await api.post(`${kind.url}${item.id}/move/`, data);
      onChanged();
    } catch (err) {
      setError(err.response?.status === 400
        ? Object.values(err.response.data).flat().join(" ")
        : "Could not save.");
    }
  }

  return (
    <div>
      <p><strong>{item.resident_name}</strong> ({item.household_code}):{" "}
        {item[kind.field]}
        {item.preferred_date && ` (prefers ${item.preferred_date})`}<br />
        {WORDS[item.status]}{item.decline_reason && `: ${item.decline_reason}`}</p>
      {item.status === "under_review" && (
        <input placeholder="Reason, if declining" value={reason} maxLength={300}
          onChange={(e) => setReason(e.target.value)} />
      )}
      {(ACTIONS[item.status] ?? []).map(([status, label]) => (
        <button key={status} onClick={() => move(status)}>{label}</button>
      ))}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

function RequestList({ kind }) {
  const [rows, setRows] = useState([]);
  const [error, setError] = useState("");

  async function load() {
    try {
      setRows((await api.get(kind.url)).data);
    } catch {
      setError("Could not load the requests.");
    }
  }

  useEffect(() => {
    api.get(kind.url)
      .then((response) => setRows(response.data))
      .catch(() => setError("Could not load the requests."));
  }, [kind.url]);

  return (
    <section>
      <h2>{kind.title}</h2>
      <button onClick={load}>Refresh</button>
      {error && <p role="alert">{error}</p>}
      {rows.length === 0 && <p>No requests.</p>}
      {rows.map((item) => (
        <RequestItem key={item.id} kind={kind} item={item} onChanged={load} />
      ))}
    </section>
  );
}

export default function RequestsPanel() {
  return KINDS.map((kind) => <RequestList key={kind.url} kind={kind} />);
}
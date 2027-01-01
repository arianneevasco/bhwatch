import { useEffect, useState } from "react";
import api from "../api/client";

const WORDS = { submitted: "Submitted", under_review: "Under review",
  accepted: "Accepted", declined: "Declined", completed: "Completed" };
const KINDS = [
  { url: "/me/concerns/", title: "Health concerns", field: "description",
    label: "Describe your concern" },
  { url: "/me/visit-requests/", title: "Home-visit requests", field: "reason",
    label: "Reason for the visit", hasDate: true },
];
const today = () => new Date().toLocaleDateString("en-CA");

function RequestBox({ kind }) {
  const [rows, setRows] = useState([]);
  const [text, setText] = useState("");
  const [date, setDate] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    try {
      setRows((await api.get(kind.url)).data);
    } catch {
      setError("Could not load your requests.");
    }
  }

  useEffect(() => {
    api.get(kind.url)
      .then((response) => setRows(response.data))
      .catch(() => setError("Could not load your requests."));
  }, [kind.url]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const data = { [kind.field]: text, notice_accepted: accepted };
    if (date) data.preferred_date = date;
    try {
      await api.post(kind.url, data);
      setText("");
      setDate("");
      setAccepted(false);
      load();
    } catch (err) {
      setError(err.response?.status === 400
        ? Object.values(err.response.data).flat().join(" ")
        : "Could not send. Try again.");
    }
  }

  return (
    <section>
      <h3>{kind.title}</h3>
      <form onSubmit={handleSubmit}>
        <p><label>{kind.label}<br />
          <textarea value={text} maxLength={1000} rows={3} cols={40}
            onChange={(e) => setText(e.target.value)} required /></label></p>
        {kind.hasDate && (
          <p><label>Preferred date (optional) <input type="date" min={today()}
            value={date} onChange={(e) => setDate(e.target.value)} /></label></p>
        )}
        <p><label><input type="checkbox" checked={accepted} required
          onChange={(e) => setAccepted(e.target.checked)} /> This form is not for
          emergencies. In an emergency, call 911 or go to the nearest health
          facility.</label></p>
        <button type="submit">Send</button>{" "}
        <button type="button" onClick={load}>Refresh</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {rows.map((r) => (
        <p key={r.id}>
          {r[kind.field]}<br />
          <strong>{WORDS[r.status]}</strong>
          {r.scheduled_date && `, scheduled ${r.scheduled_date}`}
          {r.decline_reason && `: ${r.decline_reason}`}
        </p>
      ))}
    </section>
  );
}

export default function MyRequestsPanel() {
  return KINDS.map((kind) => <RequestBox key={kind.url} kind={kind} />);
}
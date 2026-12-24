import { useEffect, useState } from "react";
import api from "../api/client";

const LABELS = { pending: "Pending", scheduled: "Scheduled", visited: "Visited",
  resolved: "Resolved", closed: "Closed" };
const NEXT = { pending: "scheduled", scheduled: "visited",
  visited: "resolved", resolved: "closed" };
const today = () => new Date().toLocaleDateString("en-CA");
const message = (err) => err.response?.status === 400
  ? Object.values(err.response.data).flat().join(" ")
  : "Could not save. Try again.";

function FollowUpItem({ item, visits, onMoved }) {
  const [date, setDate] = useState("");
  const [visit, setVisit] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const next = NEXT[item.status];

  async function move(status) {
    setError("");
    const data = { status };
    if (status === "scheduled" && date) data.scheduled_date = date;
    if (status === "visited" && visit) data.visit = visit;
    if (status === "closed" && reason) data.close_reason = reason;
    try {
      onMoved((await api.post(`/follow-ups/${item.id}/move/`, data)).data);
    } catch (err) {
      setError(message(err));
    }
  }

  return (
    <li>
      <p><strong>{item.reason}</strong>: {LABELS[item.status]}
        {item.scheduled_date && `, scheduled ${item.scheduled_date}`}
        {item.close_reason && ` (${item.close_reason})`}</p>
      {next === "scheduled" && (
        <input type="date" aria-label="Scheduled date" value={date}
          onChange={(e) => setDate(e.target.value)} />
      )}
      {next === "visited" && (
        <select aria-label="Related visit" value={visit}
          onChange={(e) => setVisit(e.target.value)}>
          <option value="">No linked visit</option>
          {visits.map((v) => <option key={v.id} value={v.id}>{v.date}: {v.purpose}</option>)}
        </select>
      )}
      {next && <button onClick={() => move(next)}>Mark {LABELS[next]}</button>}
      {next && next !== "closed" && (
        <p>
          <input placeholder="Reason for closing early" value={reason} maxLength={200}
            onChange={(e) => setReason(e.target.value)} />
          <button onClick={() => move("closed")}>Close early</button>
        </p>
      )}
      {error && <p role="alert">{error}</p>}
    </li>
  );
}

export default function VisitsPanel({ household }) {
  const [visits, setVisits] = useState([]);
  const [followUps, setFollowUps] = useState([]);
  const [form, setForm] = useState({ date: today(), purpose: "", outcome: "" });
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const params = { household: household.id };

  useEffect(() => {
    const query = { params: { household: household.id } };
    Promise.all([api.get("/visits/", query), api.get("/follow-ups/", query)])
      .then(([v, f]) => { setVisits(v.data); setFollowUps(f.data); })
      .catch(() => setError("Could not load visits."));
  }, [household.id]);

  async function addVisit(event) {
    event.preventDefault();
    setError("");
    try {
      await api.post("/visits/", { ...form, household: household.id });
      setForm({ date: today(), purpose: "", outcome: "" });
      setVisits((await api.get("/visits/", { params })).data);
    } catch (err) {
      setError(message(err));
    }
  }

  async function addFollowUp(event) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post("/follow-ups/", { reason, household: household.id });
      setFollowUps([response.data, ...followUps]);
      setReason("");
    } catch (err) {
      setError(message(err));
    }
  }

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  return (
    <div>
      <h3>Visits to {household.code}</h3>
      {error && <p role="alert">{error}</p>}
      <form onSubmit={addVisit}>
        <input type="date" name="date" aria-label="Visit date" max={today()}
          value={form.date} onChange={change} required />
        <input name="purpose" placeholder="Purpose" maxLength={200}
          value={form.purpose} onChange={change} required />
        <input name="outcome" placeholder="Outcome (optional)"
          value={form.outcome} onChange={change} />
        <button type="submit">Record visit</button>
      </form>
      <ul>
        {visits.map((v) => (
          <li key={v.id}>{v.date}: {v.purpose}{v.outcome && ` - ${v.outcome}`}</li>
        ))}
      </ul>

      <h3>Follow-ups</h3>
      <form onSubmit={addFollowUp}>
        <input placeholder="Reason" value={reason} maxLength={200}
          onChange={(e) => setReason(e.target.value)} required />
        <button type="submit">Add follow-up</button>
      </form>
      <ul>
        {followUps.map((item) => (
          <FollowUpItem key={item.id} item={item} visits={visits}
            onMoved={(saved) => setFollowUps((list) =>
              list.map((f) => (f.id === saved.id ? saved : f)))} />
        ))}
      </ul>
    </div>
  );
}
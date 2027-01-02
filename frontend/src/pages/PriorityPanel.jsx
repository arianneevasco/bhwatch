import { useEffect, useState } from "react";
import api from "../api/client";

const CRITERIA = { high_bp: "High blood pressure", low_bp: "Low blood pressure",
  abnormal_bmi: "Abnormal BMI", concern: "Unresolved concern",
  visit_request: "Pending visit request", follow_up: "Pending follow-up",
  no_recent_visit: "No recent visit", condition: "Recorded health condition" };
const BLANK = { criterion: "high_bp", points: "", days: "", approver_name: "",
  approver_position: "", approved_on: "", approval_reference: "", is_test: false };
const APPROVAL = [["approver_name", "Approver's name", "text"],
  ["approver_position", "Position", "text"], ["approved_on", "Date approved", "date"],
  ["approval_reference", "Reference", "text"]];
const message = (err) => err.response?.status === 400
  ? Object.values(err.response.data).flat().join(" ")
  : "Something went wrong.";
const fetchAll = () => Promise.all([api.get("/priority/"), api.get("/priority-rules/")]);

export default function PriorityPanel() {
  const [ranking, setRanking] = useState(null);
  const [rules, setRules] = useState([]);
  const [form, setForm] = useState(BLANK);
  const [error, setError] = useState("");

  async function load() {
    try {
      const [p, r] = await fetchAll();
      setRanking(p.data);
      setRules(r.data);
    } catch (err) {
      setError(message(err));
    }
  }

  useEffect(() => {
    fetchAll()
      .then(([p, r]) => { setRanking(p.data); setRules(r.data); })
      .catch((err) => setError(message(err)));
  }, []);

  async function run(action) {
    setError("");
    try {
      await action();
      await load();
    } catch (err) {
      setError(message(err));
    }
  }

  function saveRule(event) {
    event.preventDefault();
    const filled = Object.fromEntries(
      Object.entries(form).filter(([, value]) => value !== ""));
    run(async () => {
      await api.post("/priority-rules/", filled);
      setForm(BLANK);
    });
  }

  const change = (e) => setForm({ ...form, [e.target.name]:
    e.target.type === "checkbox" ? e.target.checked : e.target.value });

  return (
    <section>
      <h2>Household priority list</h2>
      <button onClick={load}>Recalculate</button>
      {error && <p role="alert">{error}</p>}
      {ranking && !ranking.configured && <p>No priority rule is configured.</p>}
      {ranking?.configured && ranking.households.map((h, index) => (
        <div key={h.id}>
          <p><strong>{index + 1}. {h.code}</strong> (Purok {h.purok}): {h.score} points.{" "}
            Last visit: {h.last_visit ?? "never"}</p>
          {h.breakdown.map((line) => (
            <div key={line.criterion}>
              {line.is_test && "TEST ONLY: "}{line.criterion} +{line.points}
              {line.residents.length > 0 && ` (${line.residents.join(", ")})`}
            </div>
          ))}
        </div>
      ))}

      <details>
        <summary>Priority rules</summary>
        {rules.map((r) => (
          <p key={r.id}>
            {r.is_test && "TEST ONLY: "}{CRITERIA[r.criterion]}: {r.points} points
            {r.days && `, after ${r.days} days`}, {r.active ? "ON" : "OFF"}{" "}
            <button onClick={() => run(() =>
              api.patch(`/priority-rules/${r.id}/`, { active: !r.active }))}>
              Switch {r.active ? "off" : "on"}</button>
          </p>
        ))}
        <form onSubmit={saveRule}>
          <h3>New priority rule</h3>
          <p><select name="criterion" value={form.criterion} onChange={change}
            aria-label="Criterion">
            {Object.entries(CRITERIA).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
          </select></p>
          <p><label>Points <input type="number" name="points" min={1} max={100}
            value={form.points} onChange={change} required /></label></p>
          {form.criterion === "no_recent_visit" && (
            <p><label>Days without a visit <input type="number" name="days" min={1}
              value={form.days} onChange={change} required /></label></p>
          )}
          {APPROVAL.map(([name, label, type]) => (
            <p key={name}><label>{label} <input type={type} name={name}
              value={form[name]} onChange={change} /></label></p>
          ))}
          <p><label><input type="checkbox" name="is_test" checked={form.is_test}
            onChange={change} /> TEST ONLY (not approved points)</label></p>
          <button type="submit">Save rule</button>
        </form>
      </details>
    </section>
  );
}
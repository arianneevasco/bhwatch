import { useEffect, useState } from "react";
import api from "../api/client";

const METRICS = { systolic: "Systolic blood pressure",
  diastolic: "Diastolic blood pressure", bmi: "BMI", muac_cm: "MUAC" };
const COMPARE = { at_least: "At or above", below: "Below" };
const BLANK = { metric: "systolic", comparison: "at_least", limit: "", level: "",
  min_age: "", max_age: "", approver_name: "", approver_position: "",
  approved_on: "", approval_reference: "", is_test: false };
const INPUTS = [["limit", "Limit", "number"], ["level", "Level name", "text"],
  ["min_age", "Youngest age", "number"], ["max_age", "Oldest age (optional)", "number"],
  ["approver_name", "Approver's name", "text"], ["approver_position", "Position", "text"],
  ["approved_on", "Date approved", "date"], ["approval_reference", "Reference", "text"]];
const message = (err) => err.response?.status === 400
  ? Object.values(err.response.data).flat().join(" ")
  : "Something went wrong.";

export default function AlertsPanel() {
  const [alerts, setAlerts] = useState([]);
  const [rules, setRules] = useState([]);
  const [form, setForm] = useState(BLANK);
  const [error, setError] = useState("");

  async function load() {
    try {
      const [a, r] = await Promise.all([api.get("/alerts/"), api.get("/alert-rules/")]);
      setAlerts(a.data);
      setRules(r.data);
    } catch (err) {
      setError(message(err));
    }
  }

  useEffect(() => {
    Promise.all([api.get("/alerts/"), api.get("/alert-rules/")])
      .then(([a, r]) => { setAlerts(a.data); setRules(r.data); })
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
      await api.post("/alert-rules/", filled);
      setForm(BLANK);
    });
  }

  const change = (e) => setForm({ ...form, [e.target.name]:
    e.target.type === "checkbox" ? e.target.checked : e.target.value });

  return (
    <section>
      <h2>Alerts</h2>
      <button onClick={load}>Refresh</button>
      {error && <p role="alert">{error}</p>}
      {alerts.length === 0 && <p>No alerts.</p>}
      {alerts.map((a) => (
        <p key={a.id}>
          {a.is_test && <strong>TEST ONLY: </strong>}
          <strong>{a.resident_name}</strong> ({a.household_code}), {a.date_recorded}:{" "}
          {a.metric} {a.value}, {a.comparison.toLowerCase()} {a.limit} ({a.level}){" "}
          {a.status === "open"
            ? <button onClick={() => run(() => api.post(`/alerts/${a.id}/review/`))}>
                Mark reviewed</button>
            : "Reviewed"}
        </p>
      ))}

      <details>
        <summary>Alert rules</summary>
        {rules.length === 0 && <p>No applicable rule is configured.</p>}
        {rules.map((r) => (
          <p key={r.id}>
            {r.is_test && "TEST ONLY: "}{METRICS[r.metric]} {COMPARE[r.comparison].toLowerCase()}{" "}
            {r.limit} ({r.level}), {r.active ? "ON" : "OFF"}{" "}
            <button onClick={() => run(() =>
              api.patch(`/alert-rules/${r.id}/`, { active: !r.active }))}>
              Switch {r.active ? "off" : "on"}</button>
          </p>
        ))}
        <form onSubmit={saveRule}>
          <h3>New rule</h3>
          <p><select name="metric" value={form.metric} onChange={change} aria-label="Measurement">
            {Object.entries(METRICS).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
          </select>{" "}
          <select name="comparison" value={form.comparison} onChange={change} aria-label="Condition">
            {Object.entries(COMPARE).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
          </select></p>
          {INPUTS.map(([name, label, type]) => (
            <p key={name}><label>{label} <input name={name} type={type}
              step={name === "limit" ? "0.1" : undefined} value={form[name]}
              onChange={change} required={["limit", "level", "min_age"].includes(name)} />
            </label></p>
          ))}
          <p><label><input type="checkbox" name="is_test" checked={form.is_test}
            onChange={change} /> TEST ONLY (not a real threshold)</label></p>
          <button type="submit">Save rule</button>
        </form>
      </details>
    </section>
  );
}
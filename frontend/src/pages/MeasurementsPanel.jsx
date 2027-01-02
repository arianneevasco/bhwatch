import { useEffect, useState } from "react";
import api from "../api/client";

const FIELDS = [
  ["systolic", "Systolic (mm Hg)", "1"],
  ["diastolic", "Diastolic (mm Hg)", "1"],
  ["height_cm", "Height (cm)", "0.1"],
  ["weight_kg", "Weight (kg)", "0.01"],
  ["muac_cm", "MUAC (cm)", "0.1"],
];
const today = () => new Date().toLocaleDateString("en-CA");
const blank = () => ({ visit: "", date_recorded: today(), systolic: "", diastolic: "",
  height_cm: "", weight_kg: "", muac_cm: "" });

export default function MeasurementsPanel({ resident }) {
  const url = `/residents/${resident.id}/measurements/`;
  const [rows, setRows] = useState([]);
  const [form, setForm] = useState(blank);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [visits, setVisits] = useState([]);

  useEffect(() => {
    api.get("/visits/", { params: { household: resident.household } })
      .then((response) => setVisits(response.data))
      .catch(() => setError("Could not load visits."));
  }, [resident.household]);

  useEffect(() => {
    api.get(url)
      .then((response) => setRows(response.data))
      .catch(() => setError("Could not load measurements."));
  }, [url]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    const filled = Object.fromEntries(
      Object.entries(form).filter(([, value]) => value !== ""));
    try {
      setNote("");
      const { data } = await api.post(url, filled);
      const lines = data.alerts.map((level) => `Alert: ${level}.`);
      if (data.no_rule_for.length) {
        lines.push(`No applicable rule is configured for: ${data.no_rule_for.join(", ")}.`);
      }
      setNote(lines.join(" "));
      setForm(blank());
      setRows((await api.get(url)).data);
    } catch (err) {
      setError(err.response?.status === 400
        ? Object.values(err.response.data).flat().join(" ")
        : "Could not save or reload. Check the list before trying again.");
    }
  }

  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  return (
    <div>
      <h4>Measurements</h4>
      <form onSubmit={handleSubmit}>
        <p><label>Visit <select name="visit" value={form.visit} onChange={change}>
          <option value="">No linked visit</option>
          {visits.map((v) => <option key={v.id} value={v.id}>{v.date}: {v.purpose}</option>)}
        </select></label></p>
        <p><label>Date <input type="date" name="date_recorded" max={today()}
          value={form.date_recorded} onChange={change} required /></label></p>
        {FIELDS.map(([name, label, step]) => (
          <p key={name}><label>{label} <input type="number" step={step}
            name={name} value={form[name]} onChange={change} /></label></p>
        ))}
        <button type="submit">Save measurements</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {note && <p role="status">{note}</p>}
      <table style={{ margin: "1rem auto" }}>
        <thead>
          <tr><th>Date</th><th>BP</th><th>Height</th><th>Weight</th><th>MUAC</th><th>BMI</th></tr>
        </thead>
        <tbody>
          {[...rows].reverse().map((r) => (
            <tr key={r.id}>
              <td>{r.date_recorded}{r.visit && " (visit)"}</td>
              <td>{r.systolic ? `${r.systolic}/${r.diastolic}` : "-"}</td>
              <td>{r.height_cm ?? "-"}</td>
              <td>{r.weight_kg ?? "-"}</td>
              <td>{r.muac_cm ?? "-"}</td>
              <td>{r.bmi ?? "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
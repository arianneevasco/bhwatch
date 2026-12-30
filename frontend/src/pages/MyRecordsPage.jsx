import { useEffect, useState } from "react";
import api from "../api/client";

const WORDS = { not_asked: "Not asked", never: "Never", former: "Former",
  current: "Current", active: "Active", not_active: "Not active",
  pending: "Pending", scheduled: "Scheduled", visited: "Visited",
  resolved: "Resolved", female: "Female", male: "Male" };

export default function MyRecordsPage() {
  const [records, setRecords] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/me/records/")
      .then((response) => setRecords(response.data))
      .catch(() => setError("Could not load your records."));
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!records) return <p>Loading...</p>;
  if (records.length === 0) return <p>No records are available to you.</p>;

  return records.map((r) => (
    <section key={r.name}>
      <h2>{r.name}</h2>
      <p>Household {r.household}. Born {r.birthdate}. {WORDS[r.sex]}.</p>
      <p><em>These records are for information only and are not a diagnosis.</em></p>

      <h3>Follow-ups</h3>
      {r.follow_ups.length === 0 && <p>None open.</p>}
      {r.follow_ups.map((f) => (
        <p key={f.id}>{WORDS[f.status]}
          {f.scheduled_date && `, scheduled ${f.scheduled_date}`}</p>
      ))}

      <h3>Health conditions</h3>
      {r.conditions.length === 0 && <p>None recorded.</p>}
      {r.conditions.map((c) => <p key={c.id}>{c.name} (noted {c.date_noted})</p>)}

      <h3>Habits</h3>
      {r.lifestyle
        ? <p>Smoking: {WORDS[r.lifestyle.smoking]}. Alcohol: {WORDS[r.lifestyle.alcohol]}.
            Activity: {WORDS[r.lifestyle.activity]}.</p>
        : <p>Not recorded.</p>}

      <h3>Measurements</h3>
      <table style={{ margin: "1rem auto" }}>
        <thead>
          <tr><th>Date</th><th>BP</th><th>Height</th><th>Weight</th><th>MUAC</th><th>BMI</th></tr>
        </thead>
        <tbody>
          {[...r.measurements].reverse().map((m) => (
            <tr key={m.id}>
              <td>{m.date_recorded}</td>
              <td>{m.systolic ? `${m.systolic}/${m.diastolic}` : "-"}</td>
              <td>{m.height_cm ?? "-"}</td>
              <td>{m.weight_kg ?? "-"}</td>
              <td>{m.muac_cm ?? "-"}</td>
              <td>{m.bmi ?? "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  ));
}
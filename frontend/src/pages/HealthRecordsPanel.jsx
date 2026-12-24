import { useEffect, useState } from "react";
import api from "../api/client";
import MeasurementsPanel from "./MeasurementsPanel";
import ActivationCodePanel from "./ActivationCodePanel";

const HABITS = { not_asked: "Not asked", never: "Never", former: "Former", current: "Current" };
const ACTIVITY = { not_asked: "Not asked", active: "Active", not_active: "Not active" };
const BLANK = { smoking: "not_asked", alcohol: "not_asked", activity: "not_asked" };
const FIELDS = [["smoking", "Smoking", HABITS], ["alcohol", "Alcohol", HABITS],
  ["activity", "Physical activity", ACTIVITY]];

export default function HealthRecordsPanel({ resident }) {
  const url = `/residents/${resident.id}`;
  const [conditions, setConditions] = useState([]);
  const [lifestyle, setLifestyle] = useState([]);
  const [name, setName] = useState("");
  const [habits, setHabits] = useState(BLANK);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.get(`${url}/conditions/`), api.get(`${url}/lifestyle/`)])
      .then(([c, l]) => { setConditions(c.data); setLifestyle(l.data); })
      .catch(() => setError("Could not load health records."));
  }, [url]);

  async function save(event, path, data, onSaved) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post(`${url}/${path}/`, data);
      onSaved(response.data);
    } catch {
      setError("Could not save. Check the entry and try again.");
    }
  }

  const latest = lifestyle[0];

  return (
    <div>
      <h4>Health records: {resident.first_name} {resident.last_name}</h4>
      {error && <p role="alert">{error}</p>}

      <form onSubmit={(e) => save(e, "conditions", { name }, (saved) => {
        setConditions([saved, ...conditions]);
        setName("");
      })}>
        <label>Condition <input value={name} required maxLength={100}
          onChange={(e) => setName(e.target.value)} /></label>{" "}
        <button type="submit">Add condition</button>
      </form>
      <ul>
        {conditions.map((c) => <li key={c.id}>{c.name} (noted {c.date_noted})</li>)}
      </ul>

      <form onSubmit={(e) => save(e, "lifestyle", habits, (saved) =>
        setLifestyle([saved, ...lifestyle]))}>
        {FIELDS.map(([field, label, options]) => (
          <p key={field}><label>{label}{" "}
            <select value={habits[field]}
              onChange={(e) => setHabits({ ...habits, [field]: e.target.value })}>
              {Object.entries(options).map(([value, text]) =>
                <option key={value} value={value}>{text}</option>)}
            </select>
          </label></p>
        ))}
        <button type="submit">Save habits</button>
      </form>
      {latest && (
        <p>Latest: smoking {HABITS[latest.smoking]}, alcohol {HABITS[latest.alcohol]},
          activity {ACTIVITY[latest.activity]}</p>
      )}
      <MeasurementsPanel resident={resident} />
      <ActivationCodePanel resident={resident} />
    </div>
  );
}
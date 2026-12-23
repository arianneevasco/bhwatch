import { useEffect, useState } from "react";
import api from "../api/client";
import HealthRecordsPanel from "./HealthRecordsPanel";

const EMPTY = { first_name: "", last_name: "", birthdate: "", sex: "", relationship: "" };

function age(birthdate) {
  const [year, month, day] = birthdate.split("-").map(Number);
  const today = new Date();
  const beforeBirthday = today.getMonth() + 1 < month ||
    (today.getMonth() + 1 === month && today.getDate() < day);
  return today.getFullYear() - year - (beforeBirthday ? 1 : 0);
}

export default function ResidentsPanel({ household }) {
  const [residents, setResidents] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.get("/residents/", { params: { household: household.id } })
      .then((response) => setResidents(response.data))
      .catch(() => setError("Could not load residents."));
  }, [household.id]);

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post("/residents/", { ...form, household: household.id });
      setResidents([...residents, response.data]);
      setForm(EMPTY);
    } catch (err) {
      setError(err.response?.status === 400
        ? Object.values(err.response.data).flat().join(" ")
        : "Could not save the resident.");
    }
  }

  return (
    <div>
      <h3>Residents of {household.code}</h3>
      <form onSubmit={handleSubmit}>
        <p><label>First name <input name="first_name" value={form.first_name}
          onChange={handleChange} required /></label></p>
        <p><label>Last name <input name="last_name" value={form.last_name}
          onChange={handleChange} required /></label></p>
        <p><label>Birthdate <input type="date" name="birthdate" value={form.birthdate}
          max={new Date().toLocaleDateString("en-CA")} onChange={handleChange} required /></label></p>
        <p><label>Sex <select name="sex" value={form.sex} onChange={handleChange} required>
          <option value="">Choose</option>
          <option value="female">Female</option>
          <option value="male">Male</option>
        </select></label></p>
        <p><label>Relationship <select name="relationship" value={form.relationship}
          onChange={handleChange} required>
          <option value="">Choose</option>
          <option value="head">Head</option>
          <option value="spouse">Spouse</option>
          <option value="child">Child</option>
          <option value="parent">Parent</option>
          <option value="other">Other</option>
        </select></label></p>
        <button type="submit">Add resident</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <p>Members: {residents.length}</p>
      <ul>
        {residents.map((r) => (
          <li key={r.id}>
            <button onClick={() => setSelected(r)}>
              {r.first_name} {r.last_name}, {age(r.birthdate)}, {r.sex} ({r.relationship})
            </button>
          </li>
        ))}
      </ul>
      {selected && <HealthRecordsPanel key={selected.id} resident={selected} />}
    </div>
  );
}
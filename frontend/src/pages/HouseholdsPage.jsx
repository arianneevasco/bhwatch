import { useEffect, useState } from "react";
import api from "../api/client";
import ResidentsPanel from "./ResidentsPanel";
import VisitsPanel from "./VisitsPanel";

export default function HouseholdsPage() {
  const [households, setHouseholds] = useState([]);
  const [code, setCode] = useState("");
  const [purok, setPurok] = useState("1");
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    api.get("/households/")
      .then((response) => setHouseholds(response.data))
      .catch(() => setError("Could not load households."));
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      const response = await api.post("/households/", {
        code: code.trim().toUpperCase(),
        purok,
      });
      setHouseholds([...households, response.data]);
      setCode("");
    } catch (err) {
      setError(
        err.response?.status === 400
          ? Object.values(err.response.data).flat().join(" ")
          : "Could not save the household."
      );
    }
  }

  return (
    <section>
      <h2>Households</h2>
      <form onSubmit={handleSubmit}>
        <label>Code <input value={code} required maxLength={20}
          onChange={(e) => setCode(e.target.value)} /></label>{" "}
        <label>Purok{" "}
          <select value={purok} onChange={(e) => setPurok(e.target.value)}>
            {[1, 2, 3, 4, 5, 6, 7].map((n) => <option key={n}>{n}</option>)}
          </select>
        </label>{" "}
        <button type="submit">Add household</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {households.length === 0 && <p>No households to show.</p>}
      <ul>
        {households.map((h) => (
          <li key={h.id}>
            <button onClick={() => setSelected(h)}>{h.code} (Purok {h.purok})</button>
          </li>
        ))}
      </ul>
      {selected && <VisitsPanel key={`visits-${selected.id}`} household={selected} />}
      {selected && <ResidentsPanel key={selected.id} household={selected} />}
    </section>
  );
}
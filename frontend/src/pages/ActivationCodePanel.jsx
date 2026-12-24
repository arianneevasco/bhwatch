import { useState } from "react";
import api from "../api/client";

export default function ActivationCodePanel({ resident }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function createCode() {
    setError("");
    setResult(null);
    try {
      const response = await api.post(`/residents/${resident.id}/activation-code/`);
      setResult(response.data);
    } catch (err) {
      setError(err.response?.data?.detail?.toString() ?? "Could not create a code.");
    }
  }

  return (
    <div>
      <h4>Account activation</h4>
      <button onClick={createCode}>Create activation code</button>
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p><strong style={{ fontSize: "1.5rem", letterSpacing: "0.2rem" }}>
            {result.code}</strong></p>
          <p>Give this to {resident.first_name} now. It will not be shown again.</p>
          <p>Expires {new Date(result.expires_at).toLocaleString("en-PH")}.
            Creating a new code cancels this one.</p>
        </>
      )}
    </div>
  );
}
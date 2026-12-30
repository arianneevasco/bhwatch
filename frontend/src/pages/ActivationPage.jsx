import { useState } from "react";
import api from "../api/client";

export default function ActivationPage({ onBack }) {
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    data.set("consent", data.has("consent") ? "true" : "false");
    setError("");
    setSending(true);
    try {
      await api.get("/auth/csrf/");
      await api.post("/auth/activate/", data);
      setSent(true);
    } catch (err) {
      const status = err.response?.status;
      if (status === 400) setError(Object.values(err.response.data).flat().join(" "));
      else if (status === 429) setError("Too many attempts. Try again later.");
      else setError("Could not send the request.");
    } finally {
      setSending(false);
    }
  }

  if (sent) {
    return (
      <>
        <p>Request sent. A BHW will review it.</p>
        <button onClick={onBack}>Back to login</button>
      </>
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <h2>Activate account</h2>
      <p><label>Activation code <input name="code" required /></label></p>
      <p><label>Email <input type="email" name="email" required /></label></p>
      <p><label>Password <input type="password" name="password" minLength={8} required /></label></p>
      <p><label>Valid ID <input type="file" name="id_file"
        accept="image/jpeg,image/png" required /></label></p>
      <p><label>PSA birth certificate <input type="file" name="certificate_file"
        accept="image/jpeg,image/png" required /></label></p>
      <p><label><input type="checkbox" name="consent" required /> DRAFT, not yet approved:
        I agree that BHWatch may use these documents to verify my account and
        delete them after review.</label></p>
      {error && <p role="alert">{error}</p>}
      <button type="submit" disabled={sending}>{sending ? "Sending..." : "Send request"}</button>{" "}
      <button type="button" onClick={onBack}>Back</button>
    </form>
  );
}
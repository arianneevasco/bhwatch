import { useState } from "react";
import api from "../api/client";

export default function LoginPage({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    try {
      await api.get("/auth/csrf/");
      const response = await api.post("/auth/login/", { email, password });
      onLogin(response.data);
    } catch (err) {
      setError(err.response?.data?.detail ?? "Cannot reach the server.");
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <p>
        <label>Email <input type="email" value={email} required
          onChange={(e) => setEmail(e.target.value)} /></label>
      </p>
      <p>
        <label>Password <input type="password" value={password} required
          onChange={(e) => setPassword(e.target.value)} /></label>
      </p>
      {error && <p role="alert">{error}</p>}
      <button type="submit">Log in</button>
    </form>
  );
}
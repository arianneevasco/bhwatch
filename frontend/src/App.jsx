import { useEffect, useState } from "react";
import api from "./api/client";

export default function App() {
  const [status, setStatus] = useState("Checking the server...");

  useEffect(() => {
    api.get("/health/")
      .then(() => setStatus("Server connected"))
      .catch(() => setStatus("Cannot reach the server"));
  }, []);

  return (
    <main>
      <h1>BHWatch</h1>
      <p>{status}</p>
    </main>
  );
}
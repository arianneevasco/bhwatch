import { useEffect, useState } from "react";
import api from "./api/client";
import LoginPage from "./pages/LoginPage";
import HouseholdsPage from "./pages/HouseholdsPage";
import PriorityPanel from "./pages/PriorityPanel";
import AuditLogPanel from "./pages/AuditLogPanel";
import ActivationPage from "./pages/ActivationPage";
import ActivationReviewPanel from "./pages/ActivationReviewPanel";
import MyRecordsPage from "./pages/MyRecordsPage";
import MyRequestsPanel from "./pages/MyRequestsPanel";
import RequestsPanel from "./pages/RequestsPanel";
import AlertsPanel from "./pages/AlertsPanel";

export default function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    api.get("/auth/me/")
      .then((response) => setUser(response.data))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  async function handleLogout() {
    await api.post("/auth/logout/");
    setUser(null);
  }

  if (loading) return <p>Loading...</p>;

  return (
    <main>
      <h1>BHWatch</h1>
      {user ? (
        <>
          <p>Signed in as {user.email} ({user.role})</p>
          <button onClick={handleLogout}>Log out</button>
          {user.role === "bhw" && <ActivationReviewPanel />}
          {user.role === "bhw" && <RequestsPanel />}
          {user.role === "bhw" && <AlertsPanel />}
          {user.role === "bhw" && <PriorityPanel />}
          {user.role === "bhw" && <HouseholdsPage />}
          {user.role === "bhw" && <AuditLogPanel />}
          {user.role === "resident" && <MyRecordsPage />}
          {user.role === "resident" && <MyRequestsPanel />}
        </>
      ) : (
        activating ? (
          <ActivationPage onBack={() => setActivating(false)} />
        ) : (
          <>
            <LoginPage onLogin={setUser} />
            <p><button onClick={() => setActivating(true)}>Activate my account</button></p>
          </>
        )
      )}
    </main>
  );
}
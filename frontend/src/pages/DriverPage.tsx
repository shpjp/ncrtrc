import { AlertTriangle, Check } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api";
import { useAuth } from "../AuthContext";

interface Duty {
  id: number;
  date: string;
  vehicle_id: number;
  route_id: number;
  start_time: string;
  status: string;
  ack_at: string | null;
}

interface Notice {
  id: number;
  title: string;
  body: string;
}

export default function DriverPage() {
  const { user, logout } = useAuth();
  const [duty, setDuty] = useState<Duty | null>(null);
  const [notices, setNotices] = useState<Notice[]>([]);

  const load = () => {
    api<Duty | null>("/scheduling/duties/today").then(setDuty);
    api<Notice[]>("/notices?unread_only=true").then(setNotices);
  };

  useEffect(() => {
    load();
  }, []);

  const ack = async () => {
    if (!duty) return;
    await api(`/scheduling/duties/${duty.id}/acknowledge`, { method: "POST" });
    load();
  };

  const readNotice = async (id: number) => {
    await api(`/notices/${id}/read`, { method: "POST" });
    load();
  };

  const panic = async () => {
    const vid = duty?.vehicle_id;
    const q = vid ? `?vehicle_id=${vid}` : "";
    try {
      await api(`/incidents/panic${q}`, { method: "POST" });
      alert("P1 incident created - control room notified (demo)");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unable to raise panic incident.";
      alert(message);
    }
  };

  return (
    <div className="panic-zone" style={{ padding: "1rem" }}>
      <h1>Driver app</h1>
      <p>
        {user?.full_name} | {user?.role}
      </p>
      <button className="btn" onClick={logout} style={{ marginBottom: "1rem" }}>
        Log out
      </button>

      <div className="card">
        <h3>Today&apos;s duty</h3>
        {duty ? (
          <>
            <p>Vehicle #{duty.vehicle_id} | Route #{duty.route_id}</p>
            <p>Start: {duty.start_time}</p>
            {duty.ack_at ? (
              <p style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                <Check size={16} aria-hidden />
                Acknowledged
              </p>
            ) : (
              <button className="btn" onClick={ack}>
                Acknowledge duty
              </button>
            )}
          </>
        ) : (
          <p>No published duty for today.</p>
        )}
      </div>

      <div className="card">
        <h3>Notices</h3>
        {notices.length === 0 && <p>All caught up.</p>}
        {notices.map((n) => (
          <div key={n.id} onClick={() => readNotice(n.id)} style={{ cursor: "pointer" }}>
            <strong>{n.title}</strong>
            <p>{n.body}</p>
          </div>
        ))}
      </div>

      <div className="card">
        <button className="btn btn-danger" onClick={panic} style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "0.5rem" }}>
          <AlertTriangle size={20} aria-hidden />
          PANIC
        </button>
      </div>
    </div>
  );
}

import { ArrowRight } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../api";

interface Incident {
  id: number;
  type: string;
  severity: string;
  status: string;
  description: string;
  vehicle_id: number | null;
}

export default function IncidentsPage() {
  const [items, setItems] = useState<Incident[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [detail, setDetail] = useState<{ incident: Incident; events: unknown[] } | null>(null);
  const [note, setNote] = useState("");

  const load = () => api<Incident[]>("/incidents").then(setItems);

  useEffect(() => {
    load();
  }, []);

  const open = (id: number) => {
    setSelected(id);
    api<{ incident: Incident; events: unknown[] }>(`/incidents/${id}`).then(setDetail);
  };

  const transition = async (to: string) => {
    if (!selected) return;
    await api(`/incidents/${selected}/status`, {
      method: "PATCH",
      body: JSON.stringify({ to_status: to, note }),
    });
    setNote("");
    load();
    open(selected);
  };

  const next: Record<string, string> = {
    open: "acknowledged",
    acknowledged: "in_progress",
    in_progress: "resolved",
    resolved: "closed",
  };

  return (
    <div>
      <h1>Incidents (IMS)</h1>
      <div style={{ display: "flex", gap: "1rem" }}>
        <div className="card" style={{ flex: 1 }}>
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Sev</th>
                <th>Status</th>
                <th>Type</th>
              </tr>
            </thead>
            <tbody>
              {items.map((i) => (
                <tr key={i.id} style={{ cursor: "pointer" }} onClick={() => open(i.id)}>
                  <td>{i.id}</td>
                  <td>{i.severity}</td>
                  <td>{i.status}</td>
                  <td>{i.type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {detail && (
          <div className="card" style={{ flex: 1 }}>
            <h3>#{detail.incident.id} - {detail.incident.severity}</h3>
            <p>{detail.incident.description}</p>
            <textarea
              placeholder="Note for status change"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            {next[detail.incident.status] && (
              <button
                className="btn"
                onClick={() => transition(next[detail.incident.status])}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}
              >
                <ArrowRight size={16} aria-hidden />
                {next[detail.incident.status]}
              </button>
            )}
            <pre style={{ fontSize: "0.75rem", overflow: "auto" }}>
              {JSON.stringify(detail.events, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}

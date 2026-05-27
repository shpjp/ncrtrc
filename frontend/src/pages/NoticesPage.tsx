import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";

interface Notice {
  id: number;
  title: string;
  body: string;
  audience_json?: { type: string; role?: string; depot_id?: number };
}

interface Receipt {
  user_id: number;
  username: string;
  full_name: string;
  read_at: string;
}

export default function NoticesPage() {
  const [notices, setNotices] = useState<Notice[]>([]);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [audience, setAudience] = useState("driver");
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [receipts, setReceipts] = useState<Receipt[]>([]);

  const load = () => api<Notice[]>("/notices").then(setNotices);

  useEffect(() => {
    load();
  }, []);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    await api("/notices", {
      method: "POST",
      body: JSON.stringify({
        title,
        body,
        audience: { type: "role", role: audience },
      }),
    });
    setTitle("");
    setBody("");
    load();
  };

  const showReceipts = async (id: number) => {
    if (expandedId === id) {
      setExpandedId(null);
      return;
    }
    const data = await api<Receipt[]>(`/notices/${id}/receipts`);
    setReceipts(data);
    setExpandedId(id);
  };

  return (
    <div>
      <h1>Notices (CMS)</h1>
      <form className="card" onSubmit={create}>
        <h3>Create notice</h3>
        <input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} required />
        <textarea placeholder="Body" value={body} onChange={(e) => setBody(e.target.value)} required />
        <label>Target audience</label>
        <select value={audience} onChange={(e) => setAudience(e.target.value)}>
          <option value="driver">All drivers</option>
          <option value="conductor">All conductors</option>
          <option value="depot_manager">Depot managers</option>
        </select>
        <button className="btn" type="submit">
          Publish
        </button>
      </form>
      <div className="card">
        <h3>Published notices</h3>
        {notices.length === 0 && <p>No notices yet.</p>}
        {notices.map((n) => (
          <div key={n.id} className="notice-row">
            <strong>{n.title}</strong>
            <p>{n.body}</p>
            <p className="muted">
              Audience: {n.audience_json?.type === "role" ? n.audience_json.role : "all"}
            </p>
            <button type="button" className="btn btn-secondary" onClick={() => showReceipts(n.id)}>
              {expandedId === n.id ? "Hide" : "View"} read receipts
            </button>
            {expandedId === n.id && (
              <table style={{ marginTop: "0.5rem" }}>
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Read at</th>
                  </tr>
                </thead>
                <tbody>
                  {receipts.length === 0 ? (
                    <tr>
                      <td colSpan={2}>No reads yet</td>
                    </tr>
                  ) : (
                    receipts.map((r) => (
                      <tr key={r.user_id}>
                        <td>
                          {r.full_name} ({r.username})
                        </td>
                        <td>{new Date(r.read_at).toLocaleString()}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

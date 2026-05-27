import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import { useAuth } from "../AuthContext";

interface Stop {
  id: number;
  name: string;
}

interface RouteRow {
  id: number;
  code: string;
  name: string;
  depot_id: number;
  stops: { name: string; sequence: number; planned_offset_min: number }[];
}

interface StopPick {
  stop_id: number;
  name: string;
  sequence: number;
  planned_offset_min: number;
}

interface Depot {
  id: number;
  code: string;
  name: string;
}

export default function RoutesPage() {
  const { user } = useAuth();
  const [routes, setRoutes] = useState<RouteRow[]>([]);
  const [stops, setStops] = useState<Stop[]>([]);
  const [depots, setDepots] = useState<Depot[]>([]);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [depotId, setDepotId] = useState("");
  const [picked, setPicked] = useState<StopPick[]>([]);
  const [stopToAdd, setStopToAdd] = useState("");

  const load = () => {
    api<RouteRow[]>("/scheduling/routes").then((data) => {
      setRoutes(data);
      if (!user?.depot_id && !depotId && data.length > 0) {
        setDepotId(String(data[0].depot_id));
      }
    });
    api<Stop[]>("/scheduling/stops").then(setStops);
    api<Depot[]>("/scheduling/depots").then((data) => {
      setDepots(data);
      if (!user?.depot_id && !depotId && data.length > 0) {
        setDepotId(String(data[0].id));
      }
    });
  };

  useEffect(() => {
    load();
    if (user?.depot_id) setDepotId(String(user.depot_id));
  }, [user]);

  const addStop = () => {
    const stop = stops.find((s) => String(s.id) === stopToAdd);
    if (!stop) return;
    setPicked((prev) => [
      ...prev,
      {
        stop_id: stop.id,
        name: stop.name,
        sequence: prev.length + 1,
        planned_offset_min: prev.length * 8,
      },
    ]);
    setStopToAdd("");
  };

  const removeStop = (seq: number) => {
    setPicked((prev) =>
      prev
        .filter((s) => s.sequence !== seq)
        .map((s, i) => ({ ...s, sequence: i + 1, planned_offset_min: i * 8 }))
    );
  };

  const create = async (e: FormEvent) => {
    e.preventDefault();
    await api("/scheduling/routes", {
      method: "POST",
      body: JSON.stringify({
        code,
        name,
        depot_id: Number(depotId),
        stops: picked.map(({ stop_id, sequence, planned_offset_min }) => ({
          stop_id,
          sequence,
          planned_offset_min,
        })),
      }),
    });
    setCode("");
    setName("");
    setPicked([]);
    load();
    alert("Route created");
  };

  return (
    <div>
      <h1>Routes</h1>
      <form className="card" onSubmit={create}>
        <h3>Create route</h3>
        <label>Code</label>
        <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="R-NOI-02" />
        <label>Name</label>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Sector 18 Express" />
        <label>Depot</label>
        <select value={depotId} onChange={(e) => setDepotId(e.target.value)} required>
          <option value="">Choose depot</option>
          {depots.map((d) => (
            <option key={d.id} value={d.id}>
              {d.code} - {d.name}
            </option>
          ))}
        </select>

        <label>Add stop</label>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <select value={stopToAdd} onChange={(e) => setStopToAdd(e.target.value)} style={{ flex: 1 }}>
            <option value="">Choose stop</option>
            {stops.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
          <button type="button" className="btn" onClick={addStop}>
            Add
          </button>
        </div>

        {picked.length > 0 && (
          <ol>
            {picked.map((s) => (
              <li key={s.sequence}>
                {s.sequence}. {s.name} (+{s.planned_offset_min} min){" "}
                <button type="button" onClick={() => removeStop(s.sequence)}>
                  remove
                </button>
              </li>
            ))}
          </ol>
        )}

        <button className="btn" type="submit" disabled={!code || !name || !depotId || picked.length < 2}>
          Create route
        </button>
      </form>

      <div className="card">
        <h3>Existing routes</h3>
        {routes.map((r) => (
          <div key={r.id} style={{ marginBottom: "1rem", borderBottom: "1px solid #eee", paddingBottom: "0.75rem" }}>
            <strong>
              {r.code} - {r.name}
            </strong>{" "}
            <small>(depot {r.depot_id})</small>
            <ul>
              {r.stops.map((s) => (
                <li key={s.sequence}>
                  {s.sequence}. {s.name} (+{s.planned_offset_min} min)
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

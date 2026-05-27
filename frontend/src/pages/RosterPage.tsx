import { useEffect, useState } from "react";
import { useAuth } from "../AuthContext";
import { api } from "../api";

interface Driver {
  id: number;
  full_name: string;
  username: string;
}

interface RosterCell {
  driver_id: number;
  date: string;
  duty_id: number | null;
  vehicle_id: number | null;
  vehicle_reg: string | null;
  route_id: number | null;
  route_name: string | null;
  status: string | null;
}

interface RosterData {
  depot_id: number;
  week_start: string;
  days: string[];
  drivers: Driver[];
  vehicles: { id: number; reg_no: string }[];
  routes: { id: number; code: string; name: string }[];
  cells: RosterCell[];
}

interface AssignTarget {
  driverId: number;
  driverName: string;
  date: string;
}

function yesterdayIso() {
  return new Date(Date.now() - 86400000).toISOString().slice(0, 10);
}

export default function RosterPage() {
  const { user } = useAuth();
  const [weekStart, setWeekStart] = useState(yesterdayIso());
  const [roster, setRoster] = useState<RosterData | null>(null);
  const [assign, setAssign] = useState<AssignTarget | null>(null);
  const [vehicleId, setVehicleId] = useState("");
  const [routeId, setRouteId] = useState("");
  const [publishDate, setPublishDate] = useState(
    new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  );

  const load = () =>
    api<RosterData>(`/scheduling/roster?week_start=${weekStart}`).then(setRoster);

  useEffect(() => {
    load();
  }, [weekStart]);

  const cellFor = (driverId: number, day: string) =>
    roster?.cells.find((c) => c.driver_id === driverId && c.date === day);

  const saveAssign = async () => {
    if (!assign || !vehicleId || !routeId) return;
    const q = new URLSearchParams({
      duty_date: assign.date,
      vehicle_id: vehicleId,
      driver_id: String(assign.driverId),
      route_id: routeId,
    });
    await api(`/scheduling/duties?${q}`, { method: "POST" });
    setAssign(null);
    setVehicleId("");
    setRouteId("");
    load();
  };

  const publish = async () => {
    if (!roster) return;
    const res = await api<{ published: number }>(
      `/scheduling/duties/publish?depot_id=${roster.depot_id}&duty_date=${publishDate}`,
      { method: "POST" }
    );
    load();
    alert(`Published ${res.published} duties for ${publishDate}`);
  };

  if (!roster) return <p>Loading roster...</p>;

  return (
    <div>
      <h1>Roster (Scheduling)</h1>
      <p style={{ color: "#555" }}>
        Depot #{roster.depot_id} · {user?.full_name}
      </p>

      <div className="card roster-toolbar">
        <label>
          Week starting
          <input
            type="date"
            value={weekStart}
            onChange={(e) => setWeekStart(e.target.value)}
          />
        </label>
        <label>
          Publish date
          <input
            type="date"
            value={publishDate}
            onChange={(e) => setPublishDate(e.target.value)}
          />
        </label>
        <button className="btn" onClick={publish}>
          Publish duties
        </button>
      </div>

      <div className="card roster-scroll">
        <table className="roster-grid">
          <thead>
            <tr>
              <th>Driver</th>
              {roster.days.map((d) => (
                <th key={d}>{d.slice(5)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {roster.drivers.map((driver) => (
              <tr key={driver.id}>
                <td className="driver-col">{driver.full_name}</td>
                {roster.days.map((day) => {
                  const cell = cellFor(driver.id, day);
                  const empty = !cell?.duty_id;
                  return (
                    <td
                      key={day}
                      className={`roster-cell ${empty ? "empty" : ""} ${cell?.status || ""}`}
                      onClick={() =>
                        setAssign({
                          driverId: driver.id,
                          driverName: driver.full_name,
                          date: day,
                        })
                      }
                      title="Click to assign"
                    >
                      {empty ? (
                        <span className="muted">+ assign</span>
                      ) : (
                        <>
                          <strong>{cell!.vehicle_reg}</strong>
                          <br />
                          <small>{cell!.route_name}</small>
                          <br />
                          <span className={`badge ${cell!.status}`}>{cell!.status}</span>
                        </>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {assign && (
        <div className="modal-backdrop" onClick={() => setAssign(null)}>
          <div className="modal card" onClick={(e) => e.stopPropagation()}>
            <h3>
              Assign · {assign.driverName} · {assign.date}
            </h3>
            <label>Vehicle</label>
            <select value={vehicleId} onChange={(e) => setVehicleId(e.target.value)}>
              <option value="">Select vehicle</option>
              {roster.vehicles.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.reg_no}
                </option>
              ))}
            </select>
            <label>Route</label>
            <select value={routeId} onChange={(e) => setRouteId(e.target.value)}>
              <option value="">Select route</option>
              {roster.routes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.code} - {r.name}
                </option>
              ))}
            </select>
            <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem" }}>
              <button className="btn" onClick={saveAssign} disabled={!vehicleId || !routeId}>
                Save
              </button>
              <button className="btn btn-secondary" onClick={() => setAssign(null)}>
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

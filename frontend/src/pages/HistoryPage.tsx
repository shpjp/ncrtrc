import { useState } from "react";
import { MapContainer, Polyline, TileLayer } from "react-leaflet";
import { api, type TrailPoint } from "../api";

export default function HistoryPage() {
  const [vehicleId, setVehicleId] = useState("1");
  const [day, setDay] = useState(
    new Date(Date.now() - 86400000).toISOString().slice(0, 10)
  );
  const [trail, setTrail] = useState<TrailPoint[]>([]);

  const load = () => {
    api<TrailPoint[]>(`/avls/history?vehicle_id=${vehicleId}&day=${day}`)
      .then(setTrail)
      .catch(console.error);
  };

  const center: [number, number] =
    trail.length > 0 ? [trail[0].lat, trail[0].lng] : [28.5355, 77.391];

  return (
    <div>
      <h1>Trip history</h1>
      <div className="card">
        <label>Vehicle ID</label>
        <input value={vehicleId} onChange={(e) => setVehicleId(e.target.value)} />
        <label>Date</label>
        <input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
        <button className="btn" onClick={load}>
          Load path
        </button>
      </div>
      <div className="map-wrap">
        <MapContainer center={center} zoom={13} style={{ height: "100%", width: "100%" }}>
          <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {trail.length > 1 && (
            <Polyline
              positions={trail.map((p) => [p.lat, p.lng] as [number, number])}
              color="#e67e22"
            />
          )}
        </MapContainer>
      </div>
      <p>{trail.length} pings</p>
    </div>
  );
}

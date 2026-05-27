import { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer } from "react-leaflet";
import { api, type Position, type TrailPoint } from "../api";

export default function MapPage() {
  const [positions, setPositions] = useState<Position[]>([]);
  const [selected, setSelected] = useState<Position | null>(null);
  const [trail, setTrail] = useState<TrailPoint[]>([]);
  const [depotId, setDepotId] = useState<string>("");

  const load = () => {
    const q = depotId ? `?depot_id=${depotId}` : "";
    api<Position[]>(`/avls/positions${q}`).then(setPositions).catch(console.error);
  };

  useEffect(() => {
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [depotId]);

  useEffect(() => {
    if (!selected) {
      setTrail([]);
      return;
    }
    api<TrailPoint[]>(`/avls/vehicles/${selected.vehicle_id}/trail?minutes=30`)
      .then(setTrail)
      .catch(console.error);
  }, [selected]);

  const center: [number, number] =
    positions.length > 0
      ? [positions[0].lat, positions[0].lng]
      : [28.5355, 77.391];

  return (
    <div>
      <h1>Live map (AVLS)</h1>
      <div className="card" style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
        <label>
          Depot filter{" "}
          <select value={depotId} onChange={(e) => setDepotId(e.target.value)}>
            <option value="">All</option>
            <option value="1">Noida Sec-37</option>
            <option value="2">Anand Vihar</option>
          </select>
        </label>
        <span>{positions.length} vehicles</span>
      </div>
      <div style={{ display: "flex", gap: "1rem" }}>
        <div className="map-wrap" style={{ flex: 2 }}>
          <MapContainer center={center} zoom={13} style={{ height: "100%", width: "100%" }}>
            <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
            {trail.length > 1 && (
              <Polyline
                positions={trail.map((p) => [p.lat, p.lng] as [number, number])}
                color="#0b5fff"
              />
            )}
            {positions.map((p) => (
              <CircleMarker
                key={p.vehicle_id}
                center={[p.lat, p.lng]}
                radius={8}
                eventHandlers={{ click: () => setSelected(p) }}
              >
                <Popup>
                  {p.reg_no} - {p.speed_kmh.toFixed(0)} km/h
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        </div>
        {selected && (
          <div className="card" style={{ flex: 1 }}>
            <h3>{selected.reg_no}</h3>
            <p>Driver: {selected.driver_name || "-"}</p>
            <p>Route: {selected.route_name || "-"}</p>
            <p>Speed: {selected.speed_kmh.toFixed(1)} km/h</p>
          </div>
        )}
      </div>
    </div>
  );
}

import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Layout() {
  const { user, logout } = useAuth();

  return (
    <div className="layout">
      <aside className="sidebar">
        <h2>NCRTC</h2>
        <p style={{ fontSize: "0.85rem", opacity: 0.8 }}>
          {user?.full_name} ({user?.role})
        </p>
        <nav>
          <Link to="/map">Live map</Link>
          <Link to="/history">History</Link>
          <Link to="/incidents">Incidents</Link>
          {(user?.role === "admin" || user?.role === "depot_manager") && (
            <Link to="/roster">Roster</Link>
          )}
          {user?.role === "admin" && (
            <>
              <Link to="/notices">Notices</Link>
              <Link to="/routes">Routes</Link>
            </>
          )}
          <Link to="/driver">Driver view</Link>
        </nav>
        <button className="btn" style={{ marginTop: "1rem" }} onClick={logout}>
          Log out
        </button>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}

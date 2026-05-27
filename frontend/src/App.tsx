import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./AuthContext";
import Layout from "./components/Layout";
import DriverPage from "./pages/DriverPage";
import HistoryPage from "./pages/HistoryPage";
import IncidentsPage from "./pages/IncidentsPage";
import LoginPage from "./pages/LoginPage";
import MapPage from "./pages/MapPage";
import NoticesPage from "./pages/NoticesPage";
import RosterPage from "./pages/RosterPage";
import RoutesPage from "./pages/RoutesPage";

function Private({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <p>Loading...</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AppRoutes() {
  const { user } = useAuth();
  if (user?.role === "driver" || user?.role === "conductor") {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/*"
          element={
            <Private>
              <DriverPage />
            </Private>
          }
        />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <Private>
            <Layout />
          </Private>
        }
      >
        <Route index element={<Navigate to="/map" replace />} />
        <Route path="map" element={<MapPage />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="incidents" element={<IncidentsPage />} />
        <Route path="notices" element={<NoticesPage />} />
        <Route path="routes" element={<RoutesPage />} />
        <Route path="roster" element={<RosterPage />} />
        <Route path="driver" element={<DriverPage />} />
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}

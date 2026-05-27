import { FormEvent, useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function LoginPage() {
  const { user, login } = useAuth();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("password");
  const [error, setError] = useState("");

  if (user) {
    const dest =
      user.role === "driver" || user.role === "conductor" ? "/" : "/map";
    return <Navigate to={dest} replace />;
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await login(username, password);
    } catch {
      setError("Invalid credentials");
    }
  };

  return (
    <div className="login-page card">
      <h1>NCRTC Bus System</h1>
      <p>Demo login - password for all users: <code>password</code></p>
      <form onSubmit={onSubmit}>
        <label>Username</label>
        <input value={username} onChange={(e) => setUsername(e.target.value)} />
        <label>Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        {error && <p style={{ color: "crimson" }}>{error}</p>}
        <button className="btn" type="submit">
          Sign in
        </button>
      </form>
      <p style={{ fontSize: "0.85rem", marginTop: "1rem" }}>
        Try: admin, control, manager_noida, driver1
      </p>
    </div>
  );
}

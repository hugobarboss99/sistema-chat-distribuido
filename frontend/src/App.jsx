import { useState } from "react";
import Login from "./Login.jsx";
import Chat from "./Chat.jsx";

export default function App() {
  const [session, setSession] = useState(() => {
    const raw = localStorage.getItem("session");
    return raw ? JSON.parse(raw) : null;
  });

  function handleLogin(data) {
    const s = { token: data.access_token, user: data.user };
    localStorage.setItem("session", JSON.stringify(s));
    setSession(s);
  }

  function handleLogout() {
    localStorage.removeItem("session");
    setSession(null);
  }

  if (!session) return <Login onLogin={handleLogin} />;
  return <Chat session={session} onLogout={handleLogout} />;
}

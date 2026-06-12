import { useState } from "react";
import { login, register } from "./api.js";

export default function Login({ onLogin }) {
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      if (isRegister) {
        await register(username, password);
      }
      const data = await login(username, password);
      onLogin(data);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="auth-wrapper">
      <form className="auth-card" onSubmit={submit}>
        <h1>💬 Chat Distribuído</h1>
        <h2>{isRegister ? "Criar conta" : "Entrar"}</h2>
        <input
          placeholder="Usuário"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
        <input
          type="password"
          placeholder="Senha"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        {error && <p className="error">{error}</p>}
        <button type="submit">{isRegister ? "Registrar" : "Entrar"}</button>
        <p className="toggle" onClick={() => setIsRegister(!isRegister)}>
          {isRegister
            ? "Já tem conta? Entrar"
            : "Não tem conta? Criar uma"}
        </p>
      </form>
    </div>
  );
}

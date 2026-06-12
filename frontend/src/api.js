// Todas as chamadas passam pelo gateway (mesma origem), usando caminhos relativos.

async function handle(res) {
  if (!res.ok) {
    let detail = "Erro na requisição";
    try {
      detail = (await res.json()).detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

const json = { "Content-Type": "application/json" };
const auth = (token) => ({ ...json, Authorization: `Bearer ${token}` });

export async function register(username, password) {
  return handle(
    await fetch("/api/auth/register", {
      method: "POST",
      headers: json,
      body: JSON.stringify({ username, password }),
    })
  );
}

export async function login(username, password) {
  return handle(
    await fetch("/api/auth/login", {
      method: "POST",
      headers: json,
      body: JSON.stringify({ username, password }),
    })
  );
}

export async function listUsers(token) {
  return handle(await fetch("/api/auth/users", { headers: auth(token) }));
}

export async function listConversations(token) {
  return handle(await fetch("/api/chat/conversations", { headers: auth(token) }));
}

export async function createConversation(token, body) {
  return handle(
    await fetch("/api/chat/conversations", {
      method: "POST",
      headers: auth(token),
      body: JSON.stringify(body),
    })
  );
}

export async function getMessages(token, convId) {
  return handle(
    await fetch(`/api/chat/conversations/${convId}/messages`, {
      headers: auth(token),
    })
  );
}

export function openSocket(token) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  return new WebSocket(`${proto}://${location.host}/ws?token=${token}`);
}

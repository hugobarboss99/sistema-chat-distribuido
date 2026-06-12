import { useEffect, useRef, useState } from "react";
import {
  createConversation,
  getMessages,
  listConversations,
  listUsers,
  openSocket,
} from "./api.js";

export default function Chat({ session, onLogout }) {
  const { token, user } = session;
  const [users, setUsers] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [active, setActive] = useState(null); // conversa selecionada
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [connected, setConnected] = useState(false);
  const [showNewGroup, setShowNewGroup] = useState(false);

  const wsRef = useRef(null);
  const activeRef = useRef(null);
  const bottomRef = useRef(null);

  // Mantém uma referência atual da conversa ativa para o handler do socket
  useEffect(() => {
    activeRef.current = active;
  }, [active]);

  // Carrega usuários e conversas
  async function refresh() {
    setUsers(await listUsers(token));
    setConversations(await listConversations(token));
  }

  useEffect(() => {
    refresh().catch(console.error);
  }, []);

  // Conexão WebSocket (tempo real)
  useEffect(() => {
    const ws = openSocket(token);
    wsRef.current = ws;
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (ev) => {
      const payload = JSON.parse(ev.data);
      if (payload.type !== "message") return;
      const msg = payload.data;
      // Anexa se for da conversa aberta
      if (activeRef.current && msg.conversation_id === activeRef.current.id) {
        setMessages((prev) => [...prev, msg]);
      }
    };
    return () => ws.close();
  }, [token]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function openConversation(conv) {
    setActive(conv);
    setMessages(await getMessages(token, conv.id));
  }

  async function startDirect(otherUser) {
    const conv = await createConversation(token, {
      type: "direct",
      member_ids: [otherUser.id],
    });
    await refresh();
    await openConversation(conv);
  }

  function send() {
    const content = draft.trim();
    if (!content || !active || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(
      JSON.stringify({ conversation_id: active.id, content })
    );
    setDraft("");
  }

  function conversationLabel(conv) {
    if (conv.type === "group") return conv.name || "Grupo";
    const otherId = conv.members.find((id) => id !== user.id);
    const other = users.find((u) => u.id === otherId);
    return other ? other.username : `Usuário ${otherId}`;
  }

  return (
    <div className="chat-layout">
      <aside className="sidebar">
        <div className="sidebar-header">
          <span>👤 {user.username}</span>
          <button className="link" onClick={onLogout}>
            sair
          </button>
        </div>
        <div className="status">
          {connected ? "🟢 conectado" : "🔴 desconectado"}
        </div>

        <h3>Conversas</h3>
        <ul className="list">
          {conversations.map((c) => (
            <li
              key={c.id}
              className={active?.id === c.id ? "item active" : "item"}
              onClick={() => openConversation(c)}
            >
              {c.type === "group" ? "👥 " : "💬 "}
              {conversationLabel(c)}
            </li>
          ))}
        </ul>

        <h3>Iniciar conversa (1:1)</h3>
        <ul className="list">
          {users.map((u) => (
            <li key={u.id} className="item" onClick={() => startDirect(u)}>
              {u.username}
            </li>
          ))}
        </ul>

        <button className="newgroup" onClick={() => setShowNewGroup(true)}>
          + Novo grupo (1:N)
        </button>
      </aside>

      <main className="main">
        {active ? (
          <>
            <header className="main-header">{conversationLabel(active)}</header>
            <div className="messages">
              {messages.map((m) => (
                <div
                  key={m.id}
                  className={
                    m.sender_id === user.id ? "msg mine" : "msg theirs"
                  }
                >
                  {active.type === "group" && m.sender_id !== user.id && (
                    <span className="author">{m.sender_username}</span>
                  )}
                  <span className="content">{m.content}</span>
                </div>
              ))}
              <div ref={bottomRef} />
            </div>
            <div className="composer">
              <input
                placeholder="Digite uma mensagem..."
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && send()}
              />
              <button onClick={send}>Enviar</button>
            </div>
          </>
        ) : (
          <div className="empty">Selecione uma conversa para começar 💬</div>
        )}
      </main>

      {showNewGroup && (
        <NewGroupModal
          users={users}
          token={token}
          onClose={() => setShowNewGroup(false)}
          onCreated={async (conv) => {
            setShowNewGroup(false);
            await refresh();
            await openConversation(conv);
          }}
        />
      )}
    </div>
  );
}

function NewGroupModal({ users, token, onClose, onCreated }) {
  const [name, setName] = useState("");
  const [selected, setSelected] = useState([]);

  function toggle(id) {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  async function create() {
    if (!name.trim() || selected.length === 0) return;
    const conv = await createConversation(token, {
      type: "group",
      name: name.trim(),
      member_ids: selected,
    });
    onCreated(conv);
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h3>Novo grupo</h3>
        <input
          placeholder="Nome do grupo"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <p>Selecione os participantes:</p>
        <ul className="list">
          {users.map((u) => (
            <li
              key={u.id}
              className={selected.includes(u.id) ? "item active" : "item"}
              onClick={() => toggle(u.id)}
            >
              {selected.includes(u.id) ? "☑ " : "☐ "}
              {u.username}
            </li>
          ))}
        </ul>
        <div className="modal-actions">
          <button className="link" onClick={onClose}>
            cancelar
          </button>
          <button onClick={create}>Criar</button>
        </div>
      </div>
    </div>
  );
}

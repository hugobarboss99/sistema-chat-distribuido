# Sistema de Chat Distribuído

Trabalho Final — Sistemas Distribuídos (CEFET-MG, 2026/1)

Plataforma de mensagens em tempo real com arquitetura de **microsserviços**,
**alta disponibilidade**, **comunicação em tempo real** (WebSockets) e
**escalabilidade horizontal** (múltiplas instâncias atrás de um load balancer,
sincronizadas via Redis Pub/Sub).

## Arquitetura

```
                       ┌─────────────┐
   Browser  ─────────► │   Gateway   │  Nginx (load balancer + roteamento)
   (React SPA)         └──────┬──────┘
                              │
            ┌─────────────────┼──────────────────┐
            ▼                 ▼                   ▼
      ┌──────────┐      ┌─────────┐         ┌─────────┐
      │   Auth   │      │ Chat #1 │  ◄────►  │ Chat #2 │   (escala horizontal)
      │ (FastAPI)│      │  (WS)   │  Redis   │  (WS)   │
      └────┬─────┘      └────┬────┘ Pub/Sub  └────┬────┘
           │                 └─────────┬──────────┘
           ▼                           ▼
     ┌──────────┐               ┌──────────┐   ┌──────────┐
     │PostgreSQL│               │  Redis   │   │ MongoDB  │
     │(usuários)│               │(pub/sub) │   │(mensagens)│
     └──────────┘               └──────────┘   └──────────┘
```

### Componentes

| Componente | Tecnologia | Papel |
|---|---|---|
| **Gateway** | Nginx | Ponto único de entrada, roteamento e **balanceamento de carga** |
| **Auth Service** | FastAPI + PostgreSQL | Registro, login, JWT, lista de usuários |
| **Chat Service** (x2) | FastAPI + WebSockets + MongoDB | Conversas, mensagens, entrega em tempo real |
| **Redis** | Pub/Sub | Sincroniza mensagens entre instâncias de chat |
| **Frontend** | React + Vite | Interface de chat responsiva |

### Como a escalabilidade horizontal funciona

Cada instância de chat mantém apenas suas conexões WebSocket **locais**. Ao
enviar uma mensagem, a instância a persiste no MongoDB e **publica num canal
Redis**. Todas as instâncias estão inscritas nesse canal e entregam a mensagem
aos destinatários conectados localmente. Assim, dois usuários conectados em
instâncias diferentes (graças ao balanceamento do Nginx) conversam normalmente.
Adicionar mais instâncias é só replicar o serviço — daí a *escala horizontal*.

## Como executar

Pré-requisito: Docker + Docker Compose.

```bash
docker compose up --build
```

Acesse **http://localhost:8080**. Abra duas abas (ou dois navegadores),
registre dois usuários e converse em tempo real.

> Para escalar ainda mais o chat, basta adicionar `chat3`, `chat4`... no
> `docker-compose.yml` e incluí-los no `upstream chat_service` do
> `nginx/gateway.conf`.

## Funcionalidades

- Registro / login com senha (hash bcrypt) e autenticação via **JWT**.
- Mensagens **1:1** (privadas) e **1:N** (grupos).
- Entrega em **tempo real** via WebSocket.
- **Histórico** persistido (mensagens no MongoDB, usuários no PostgreSQL).
- Interface responsiva (desktop e mobile).

## Testes

### Unitários e de integração

```bash
# Serviço de Auth
cd services/auth && pip install -r requirements.txt && pytest

# Serviço de Chat
cd services/chat && pip install -r requirements.txt && pytest
```

- **Auth**: validação de credenciais, login inválido, duplicidade, rotas protegidas.
- **Chat**: criação de conversas 1:1 e 1:N, deduplicação, controle de acesso ao histórico, rejeição de token inválido.

### Teste de concorrência/carga (≥10 usuários simultâneos)

Com o sistema rodando (`docker compose up`):

```bash
cd tests/load
pip install -r requirements.txt
python load_test.py --users 10 --messages 5
```

Reporta vazão e latência de entrega, evidenciando o balanceamento de carga
entre `chat1` e `chat2`.

## Estrutura

```
.
├── docker-compose.yml        # orquestra todos os serviços
├── nginx/gateway.conf        # load balancer / gateway
├── services/
│   ├── auth/                 # serviço de autenticação (FastAPI + PostgreSQL)
│   └── chat/                 # serviço de chat (FastAPI + WS + MongoDB + Redis)
├── frontend/                 # SPA React + Vite
└── tests/load/               # teste de carga (10+ usuários simultâneos)
```

## Mapeamento dos requisitos do enunciado

| Requisito | Onde é atendido |
|---|---|
| ≥2 microsserviços independentes | `services/auth` + `services/chat` |
| Comunicação assíncrona / push | WebSockets (`services/chat/app/ws.py`) |
| Banco de dados | PostgreSQL (usuários) + MongoDB (mensagens) |
| Alta disponibilidade | 2 instâncias de chat; se uma cai, o gateway usa a outra |
| Escalabilidade horizontal | Redis Pub/Sub + `upstream` do Nginx |
| Balanceamento de carga | Nginx (round-robin entre `chat1`/`chat2`) |
| Mensagens 1:1 e 1:N | conversas `direct` / `group` |
| Front-end responsivo | `frontend/` (React) |
| Testes unitários/integração/carga | `services/*/tests` + `tests/load` |
```

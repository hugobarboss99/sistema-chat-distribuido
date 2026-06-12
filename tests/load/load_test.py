"""Teste de Concorrência/Carga do Sistema de Chat Distribuído.

Simula N usuários simultâneos que:
  1. se registram e fazem login (via serviço de Auth, atrás do gateway);
  2. abrem uma conexão WebSocket (balanceada entre as instâncias de chat);
  3. trocam mensagens num grupo comum (1:N).

Mede vazão (throughput) e latência de entrega, comprovando a escalabilidade
horizontal e o balanceamento de carga.

Uso:
    pip install httpx websockets
    python load_test.py --users 10 --messages 5 --base http://localhost:8080
"""

import argparse
import asyncio
import json
import statistics
import time

import httpx
import websockets


async def setup_users(base: str, n: int):
    creds = []
    async with httpx.AsyncClient(timeout=30) as client:
        for i in range(n):
            username = f"loaduser{i}"
            await client.post(
                f"{base}/api/auth/register",
                json={"username": username, "password": "pw"},
            )
            r = await client.post(
                f"{base}/api/auth/login",
                json={"username": username, "password": "pw"},
            )
            r.raise_for_status()
            d = r.json()
            creds.append((username, d["access_token"], d["user"]["id"]))

        # Cria um grupo com todos os usuários (mensagens 1:N)
        owner_token = creds[0][1]
        member_ids = [c[2] for c in creds]
        r = await client.post(
            f"{base}/api/chat/conversations",
            headers={"Authorization": f"Bearer {owner_token}"},
            json={"type": "group", "name": "LoadTest", "member_ids": member_ids},
        )
        r.raise_for_status()
        conv_id = r.json()["id"]
    return creds, conv_id


async def user_session(ws_base, conv_id, cred, n_messages, results, start_evt):
    username, token, uid = cred
    latencies = []
    received = 0
    url = f"{ws_base}/ws?token={token}"

    async with websockets.connect(url, max_size=None) as ws:
        await start_evt.wait()

        async def receiver():
            nonlocal received
            try:
                while True:
                    raw = await asyncio.wait_for(ws.recv(), timeout=10)
                    msg = json.loads(raw)["data"]
                    received += 1
                    if msg["sender_id"] == uid:
                        try:
                            sent_ts = float(msg["content"].rsplit("|", 1)[1])
                            latencies.append((time.time() - sent_ts) * 1000)
                        except (IndexError, ValueError):
                            pass
            except asyncio.TimeoutError:
                pass

        recv_task = asyncio.create_task(receiver())
        for i in range(n_messages):
            content = f"{username} #{i}|{time.time()}"
            await ws.send(json.dumps({"conversation_id": conv_id, "content": content}))
            await asyncio.sleep(0.1)

        await asyncio.sleep(3)  # aguarda entregas pendentes
        recv_task.cancel()

    results.append(
        {"user": username, "sent": n_messages, "received": received, "latencies": latencies}
    )


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--users", type=int, default=10)
    parser.add_argument("--messages", type=int, default=5)
    parser.add_argument("--base", default="http://localhost:8080")
    args = parser.parse_args()

    ws_base = args.base.replace("http://", "ws://").replace("https://", "wss://")

    print(f"Configurando {args.users} usuários...")
    creds, conv_id = await setup_users(args.base, args.users)

    results = []
    start_evt = asyncio.Event()
    tasks = [
        asyncio.create_task(
            user_session(ws_base, conv_id, c, args.messages, results, start_evt)
        )
        for c in creds
    ]

    await asyncio.sleep(1)  # garante que todos conectaram
    print("Disparando mensagens...")
    t0 = time.time()
    start_evt.set()
    await asyncio.gather(*tasks)
    elapsed = time.time() - t0

    all_lat = [lat for r in results for lat in r["latencies"]]
    total_sent = sum(r["sent"] for r in results)
    total_recv = sum(r["received"] for r in results)

    print("\n===== RESULTADO DO TESTE DE CARGA =====")
    print(f"Usuários simultâneos : {args.users}")
    print(f"Mensagens enviadas   : {total_sent}")
    print(f"Entregas (total)     : {total_recv}")
    print(f"Tempo total          : {elapsed:.2f} s")
    print(f"Vazão                : {total_sent / elapsed:.1f} msg/s enviadas")
    if all_lat:
        p95 = sorted(all_lat)[max(0, int(len(all_lat) * 0.95) - 1)]
        print(
            f"Latência (ms)        : min {min(all_lat):.1f} | "
            f"média {statistics.mean(all_lat):.1f} | "
            f"p95 {p95:.1f} | max {max(all_lat):.1f}"
        )


if __name__ == "__main__":
    asyncio.run(main())

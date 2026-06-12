"""Testes unitários do Serviço de Chat (conversas e controle de acesso)."""


async def test_create_direct_conversation(client, make_token):
    token = make_token(1, "alice")
    r = await client.post(
        "/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "direct", "member_ids": [2]},
    )
    assert r.status_code == 200
    body = r.json()
    assert sorted(body["members"]) == [1, 2]
    assert body["type"] == "direct"


async def test_direct_conversation_is_deduplicated(client, make_token):
    token = make_token(1, "alice")
    h = {"Authorization": f"Bearer {token}"}
    r1 = await client.post("/conversations", headers=h, json={"type": "direct", "member_ids": [2]})
    r2 = await client.post("/conversations", headers=h, json={"type": "direct", "member_ids": [2]})
    assert r1.json()["id"] == r2.json()["id"]


async def test_create_group_conversation(client, make_token):
    token = make_token(1, "alice")
    r = await client.post(
        "/conversations",
        headers={"Authorization": f"Bearer {token}"},
        json={"type": "group", "name": "Equipe", "member_ids": [2, 3, 4]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["type"] == "group"
    assert body["name"] == "Equipe"
    assert sorted(body["members"]) == [1, 2, 3, 4]


async def test_list_conversations_only_mine(client, make_token):
    token1 = make_token(1, "alice")
    await client.post(
        "/conversations",
        headers={"Authorization": f"Bearer {token1}"},
        json={"type": "direct", "member_ids": [2]},
    )
    # Usuário 5 não participa de nenhuma conversa
    token5 = make_token(5, "frank")
    r = await client.get("/conversations", headers={"Authorization": f"Bearer {token5}"})
    assert r.status_code == 200
    assert r.json() == []


async def test_messages_access_control(client, make_token):
    token1 = make_token(1, "alice")
    r = await client.post(
        "/conversations",
        headers={"Authorization": f"Bearer {token1}"},
        json={"type": "direct", "member_ids": [2]},
    )
    conv_id = r.json()["id"]

    # Usuário 3 não é membro -> 403
    token3 = make_token(3, "mallory")
    r = await client.get(
        f"/conversations/{conv_id}/messages",
        headers={"Authorization": f"Bearer {token3}"},
    )
    assert r.status_code == 403


async def test_invalid_token_rejected(client):
    r = await client.get(
        "/conversations", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert r.status_code == 401

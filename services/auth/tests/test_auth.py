"""Testes unitários do Serviço de Autenticação (validação de credenciais)."""


async def test_register_and_login(client):
    r = await client.post("/register", json={"username": "alice", "password": "secret"})
    assert r.status_code == 201
    assert r.json()["username"] == "alice"

    r = await client.post("/login", json={"username": "alice", "password": "secret"})
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["user"]["username"] == "alice"


async def test_login_wrong_password(client):
    await client.post("/register", json={"username": "bob", "password": "secret"})
    r = await client.post("/login", json={"username": "bob", "password": "wrong"})
    assert r.status_code == 401


async def test_login_unknown_user(client):
    r = await client.post("/login", json={"username": "ghost", "password": "x"})
    assert r.status_code == 401


async def test_duplicate_username(client):
    await client.post("/register", json={"username": "carol", "password": "x"})
    r = await client.post("/register", json={"username": "carol", "password": "y"})
    assert r.status_code == 400


async def test_protected_route_requires_token(client):
    r = await client.get("/users")
    assert r.status_code == 403  # HTTPBearer sem credenciais


async def test_list_users_excludes_self(client):
    await client.post("/register", json={"username": "dave", "password": "x"})
    await client.post("/register", json={"username": "erin", "password": "x"})
    login = await client.post("/login", json={"username": "dave", "password": "x"})
    token = login.json()["access_token"]

    r = await client.get("/users", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    usernames = [u["username"] for u in r.json()]
    assert "erin" in usernames
    assert "dave" not in usernames

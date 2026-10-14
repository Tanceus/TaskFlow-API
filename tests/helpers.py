def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register(client, email: str, password: str = "password123", full_name: str = "Ada Lovelace"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )


def login(client, email: str, password: str = "password123"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def register_and_login(
    client,
    email: str = "ada@example.com",
    password: str = "password123",
    full_name: str = "Ada Lovelace",
) -> str:
    created = register(client, email, password, full_name)
    assert created.status_code == 201, created.text
    logged_in = login(client, email, password)
    assert logged_in.status_code == 200, logged_in.text
    return logged_in.json()["access_token"]


def create_task(client, token: str, **fields):
    payload = {"title": "Write tests"}
    payload.update(fields)
    return client.post("/api/v1/tasks", json=payload, headers=auth_header(token))

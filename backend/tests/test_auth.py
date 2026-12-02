"""Auth: sign up, log in, protected routes, and one student's data staying private."""

import pytest
from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from tests.conftest import signup


def test_signup_returns_a_token_and_the_new_user(client):
    response = client.post(
        "/auth/signup", json={"name": "Asha", "email": "Asha@Example.com", "password": "Password@123"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["access_token"]
    assert body["user"]["email"] == "asha@example.com"  # stored in lower case
    assert body["user"]["is_admin"] is False
    assert body["user"]["placement_done"] is False
    assert body["user"]["current_level"] == 1


def test_password_is_stored_as_a_bcrypt_hash_not_plain_text(client):
    signup(client)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "asha@example.com"))
    assert user.password_hash != "Password@123"
    assert user.password_hash.startswith("$2")  # bcrypt hashes start with $2a$ / $2b$


def test_signup_rejects_a_duplicate_email(client):
    signup(client)
    response = client.post(
        "/auth/signup", json={"name": "Other", "email": "asha@example.com", "password": "Password@123"}
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "Asha", "email": "asha@example.com", "password": "short"},   # password too short
        {"name": "Asha", "email": "not-an-email", "password": "Password@123"},
        {"name": "  ", "email": "asha@example.com", "password": "Password@123"},
    ],
)
def test_signup_rejects_bad_input(client, payload):
    assert client.post("/auth/signup", json=payload).status_code == 422


def test_login_with_the_right_password(client):
    signup(client)
    response = client.post("/auth/login", json={"email": "asha@example.com", "password": "Password@123"})
    assert response.status_code == 200
    token = response.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Asha"


def test_login_with_the_wrong_password_or_unknown_email(client):
    signup(client)
    wrong = client.post("/auth/login", json={"email": "asha@example.com", "password": "WrongPassword1"})
    unknown = client.post("/auth/login", json={"email": "nobody@example.com", "password": "Password@123"})
    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]  # no hint about which emails exist


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/auth/me"),
        ("get", "/dashboard"),
        ("get", "/levels"),
        ("get", "/lessons/emergency-fund"),
        ("get", "/quiz/placement"),
        ("get", "/expenses"),
        ("post", "/expenses"),
        ("post", "/tutor/ask"),
        ("get", "/admin/tutor-log"),
    ],
)
def test_protected_routes_without_a_token_return_401(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_a_forged_or_garbage_token_returns_401(client):
    response = client.get("/dashboard", headers={"Authorization": "Bearer not.a.real.token"})
    assert response.status_code == 401


def test_user_a_cannot_read_edit_or_delete_user_b_expenses(client):
    asha = signup(client, "asha@example.com", "Asha")
    bala = signup(client, "bala@example.com", "Bala")

    expense = {"amount_paise": 25000, "category": "Food", "spent_on": "2025-01-01", "note": "Asha's lunch"}
    created = client.post("/expenses", json=expense, headers=asha)
    assert created.status_code == 201
    expense_id = created.json()["id"]

    # Bala's list and summary do not include Asha's expense.
    assert client.get("/expenses?month=2025-01", headers=bala).json() == []
    assert client.get("/expenses/summary?month=2025-01", headers=bala).json()["total_paise"] == 0

    # Bala cannot edit or delete it, even knowing its id. It looks like it does not exist.
    edit = client.put(f"/expenses/{expense_id}", json={**expense, "amount_paise": 1}, headers=bala)
    assert edit.status_code == 404
    assert client.delete(f"/expenses/{expense_id}", headers=bala).status_code == 404

    # Asha's expense is untouched.
    mine = client.get("/expenses?month=2025-01", headers=asha).json()
    assert len(mine) == 1
    assert mine[0]["amount_paise"] == 25000
    assert mine[0]["note"] == "Asha's lunch"


def test_expense_add_edit_delete_for_the_owner(client):
    asha = signup(client)
    expense = {"amount_paise": 12050, "category": "Travel", "spent_on": "2025-01-03", "note": "Bus pass"}
    expense_id = client.post("/expenses", json=expense, headers=asha).json()["id"]

    edited = client.put(f"/expenses/{expense_id}", json={**expense, "amount_paise": 15000}, headers=asha)
    assert edited.status_code == 200
    assert edited.json()["amount_paise"] == 15000

    summary = client.get("/expenses/summary?month=2025-01", headers=asha).json()
    assert summary["total_paise"] == 15000
    assert {"category": "Travel", "total_paise": 15000} in summary["by_category"]

    assert client.delete(f"/expenses/{expense_id}", headers=asha).status_code == 204
    assert client.get("/expenses?month=2025-01", headers=asha).json() == []


@pytest.mark.parametrize(
    "change",
    [{"amount_paise": 0}, {"amount_paise": -500}, {"category": "Yachts"}, {"spent_on": "2999-01-01"}],
)
def test_expense_rejects_bad_input(client, change):
    asha = signup(client)
    expense = {"amount_paise": 1000, "category": "Food", "spent_on": "2025-01-03", "note": ""}
    response = client.post("/expenses", json={**expense, **change}, headers=asha)
    assert response.status_code in (400, 422)


def test_a_student_cannot_open_the_admin_tutor_log(client):
    asha = signup(client)
    assert client.get("/admin/tutor-log", headers=asha).status_code == 403

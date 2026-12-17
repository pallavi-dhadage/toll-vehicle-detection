"""Tests for authentication, JWT validation, and RBAC authorization."""

from tests.conftest import signup_and_login


def test_signup_login_and_rbac(client):
    # First user becomes admin automatically
    admin_token = signup_and_login(client, "admin1", "admin1@example.com")
    me_admin = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert me_admin.status_code == 200
    assert me_admin.json()["role"] == "admin"

    # Second user becomes operator
    op_token = signup_and_login(client, "operator1", "op1@example.com")
    me_op = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {op_token}"}
    )
    assert me_op.status_code == 200
    assert me_op.json()["role"] == "operator"

    # Operator cannot access admin-only stats
    forbidden = client.get(
        "/api/v1/admin/stats", headers={"Authorization": f"Bearer {op_token}"}
    )
    assert forbidden.status_code == 403

    # Admin can access admin stats
    ok = client.get(
        "/api/v1/admin/stats", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert ok.status_code == 200
    assert ok.json()["total_users"] == 2
    assert ok.json()["lpr_enabled"] is False


def test_invalid_login_rejected(client):
    signup_and_login(client, "user1", "u1@example.com")
    bad = client.post(
        "/api/v1/auth/login",
        json={"username": "user1", "password": "WrongPassword1"},
    )
    assert bad.status_code == 401

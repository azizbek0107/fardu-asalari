from typing import Any

from tests.conftest import PASSWORD, Api, code


def test_first_pin_then_unlock(admin: Api) -> None:
    assert admin.get("/auth/me")["has_pin"] is False
    admin.post("/auth/pin/verify", {"pin": "4826"}, 422)  # not set yet
    admin.put("/auth/pin", {"pin": "48a6"}, 422)
    assert code(admin.call("PUT", "/auth/pin", 422, json={"pin": "1234"})) == "weak_pin"
    assert code(admin.call("PUT", "/auth/pin", 422, json={"pin": "7777"})) == "weak_pin"
    admin.call("PUT", "/auth/pin", 204, json={"pin": "4826"})
    assert admin.get("/auth/me")["has_pin"] is True
    admin.post("/auth/pin/verify", {"pin": "4826"}, 204)
    wrong = admin.post("/auth/pin/verify", {"pin": "1111"}, 422)
    assert code(wrong) == "invalid_pin" and wrong["error"]["details"]["left"] == 4


def test_changing_pin_needs_password(admin: Api) -> None:
    admin.call("PUT", "/auth/pin", 204, json={"pin": "4826"})
    assert code(admin.call("PUT", "/auth/pin", 422, json={"pin": "5937"})) == "invalid_password"
    assert (
        code(admin.call("PUT", "/auth/pin", 422, json={"pin": "5937", "password": "xato"}))
        == "invalid_password"
    )
    admin.call("PUT", "/auth/pin", 204, json={"pin": "5937", "password": PASSWORD})
    admin.post("/auth/pin/verify", {"pin": "5937"}, 204)


def test_five_wrong_pins_end_the_session(admin: Api) -> None:
    admin.call("PUT", "/auth/pin", 204, json={"pin": "4826"})
    for left in (4, 3, 2, 1):
        assert admin.post("/auth/pin/verify", {"pin": "0001"}, 422)["error"]["details"]["left"] == left
    assert code(admin.post("/auth/pin/verify", {"pin": "0001"}, 401)) == "pin_locked"
    admin.get("/auth/me", 401)  # the session is gone: password login needed


def test_correct_pin_resets_the_counter(admin: Api) -> None:
    admin.call("PUT", "/auth/pin", 204, json={"pin": "4826"})
    for _ in range(3):
        admin.post("/auth/pin/verify", {"pin": "0001"}, 422)
    admin.post("/auth/pin/verify", {"pin": "4826"}, 204)
    body: Any = admin.post("/auth/pin/verify", {"pin": "0001"}, 422)
    assert body["error"]["details"]["left"] == 4
    assert [a["action"] for a in admin.get("/audit-logs", entity_type="user")["items"]] == ["auth.pin_set"]

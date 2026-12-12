from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.modules.payments.models import Payment, PaymentKind
from app.modules.sales.models import Sale
from tests.conftest import Api, Factory, code


@pytest.fixture
def sub(make: Factory) -> Any:
    """A 300 000 sale on credit to a registered customer."""
    product = make.stocked_product(price="300000.00")
    return make.sell(product["id"], customer_id=make.customer()["id"])


def pay(sub: Any, method: str, amount: str) -> dict[str, str]:
    return {
        "customer_id": sub["customer_id"],
        "sale_id": sub["id"],
        "method_id": method,
        "amount": amount,
    }


def ledger_total(db: Session, sub_id: str) -> Decimal:
    rows = db.execute(
        select(Payment.kind, func.sum(Payment.amount)).where(Payment.sale_id == sub_id).group_by(Payment.kind)
    )
    totals = {kind: amount for kind, amount in rows}
    return totals.get(PaymentKind.PAYMENT, Decimal(0)) - totals.get(PaymentKind.REFUND, Decimal(0))


def test_partial_payments_until_paid(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    for amount in ("100000.10", "199999.90"):
        admin.post("/payments", pay(sub, make.method(), amount))
    state = admin.get(f"/sales/{sub['id']}")
    assert state["paid_amount"] == "300000.00" and state["balance"] == "0.00"
    assert code(admin.post("/payments", pay(sub, make.method(), "0.01"), 422)) == "overpayment"
    assert ledger_total(db, sub["id"]) == Decimal("300000.00")


@pytest.mark.parametrize("amount", ["0", "-5", "1.001", "abc", "1e20", "NaN", "Infinity"])
def test_invalid_amounts(admin: Api, make: Factory, sub: Any, amount: str) -> None:
    admin.post("/payments", pay(sub, make.method(), amount), 422)


def test_tenths_do_not_drift(admin: Api, make: Factory, sub: Any) -> None:
    for _ in range(10):
        admin.post("/payments", pay(sub, make.method(), "0.10"))
    assert admin.get(f"/sales/{sub['id']}")["paid_amount"] == "1.00"


def test_idempotency_key_is_required(admin: Api, make: Factory, sub: Any) -> None:
    response = admin.client.post(
        "/api/v1/payments",
        headers={"Authorization": admin.headers["Authorization"]},
        json=pay(sub, make.method(), "1.00"),
    )
    assert response.status_code == 422


def test_same_key_pays_once(admin: Api, make: Factory, sub: Any, login: Callable[..., Api]) -> None:
    body = pay(sub, make.method(), "50000.00")
    first = admin.post("/payments", body, key="pay-key-001")
    assert admin.post("/payments", body, key="pay-key-001")["id"] == first["id"]
    assert admin.get("/payments")["total"] == 1
    assert code(admin.post("/payments", {**body, "amount": "1.00"}, 409, key="pay-key-001")) == (
        "idempotency_key_reused"
    )
    # The key of one cashier cannot reveal or replay another cashier's payment.
    login("ADMIN").post("/payments", body, 409, key="pay-key-001")


def test_parallel_identical_requests_pay_once(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    body = pay(sub, make.method(), "50000.00")
    with ThreadPoolExecutor(8) as pool:
        ids = {
            r["id"] for r in pool.map(lambda _: admin.post("/payments", body, key="pay-key-par"), range(8))
        }
    assert len(ids) == 1
    assert ledger_total(db, sub["id"]) == Decimal("50000.00")


def test_parallel_payments_never_exceed_the_price(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    body = pay(sub, make.method(), "100000.00")

    def attempt(_: int) -> int:
        headers = {**admin.headers, "Idempotency-Key": f"par-{_:010d}"}
        return admin.client.post("/api/v1/payments", headers=headers, json=body).status_code

    with ThreadPoolExecutor(8) as pool:
        statuses = list(pool.map(attempt, range(8)))
    assert sorted(statuses) == [201] * 3 + [422] * 5
    assert ledger_total(db, sub["id"]) == Decimal("300000.00")
    assert db.get_one(Sale, sub["id"]).paid_amount == Decimal("300000.00")


def test_payment_for_foreign_sale(admin: Api, make: Factory, sub: Any) -> None:
    body = {**pay(sub, make.method(), "1.00"), "customer_id": make.customer()["id"]}
    admin.post("/payments", body, 404)


def test_payment_without_sale(admin: Api, make: Factory) -> None:
    customer = make.customer()
    body = {"customer_id": customer["id"], "method_id": make.method("CLICK"), "amount": "15000.00"}
    admin.post("/payments", body, 422)  # sale purpose needs a sale
    paid = admin.post("/payments", {**body, "purpose": "SERVICE", "note": "Bog'ni changlatish"})
    assert paid["method_name"] == "Click" and paid["receipt_no"] == 1
    admin.post("/payments", {**body, "purpose": "SERVICE", "sale_id": customer["id"]}, 422)


def test_cancelled_sale_takes_no_money(admin: Api, make: Factory, sub: Any) -> None:
    admin.post(f"/sales/{sub['id']}/cancel", {"reason": "bekor"}, 200)
    assert code(admin.post("/payments", pay(sub, make.method(), "1.00"), 422)) == "cancelled"


def test_refund_keeps_original_and_restores_debt(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    payment = admin.post("/payments", pay(sub, make.method(), "300000.00"))
    url = f"/payments/{payment['id']}/refund"
    admin.post(url, {"amount": "100000.00", "reason": ""}, 422)
    refund = admin.post(url, {"amount": "100000.00", "reason": "xato to'lov"}, key="refund-key-1")
    assert refund["kind"] == "REFUND" and refund["refund_of_id"] == payment["id"]
    assert admin.post(url, {"amount": "100000.00", "reason": "xato to'lov"}, key="refund-key-1") == refund
    original = admin.get(f"/payments/{payment['id']}")
    assert original["amount"] == "300000.00" and original["refunded_amount"] == "100000.00"
    assert admin.get(f"/sales/{sub['id']}")["balance"] == "100000.00"
    assert code(admin.post(url, {"amount": "200000.01", "reason": "ortiqcha"}, 422)) == "refund_too_big"
    assert code(
        admin.post(f"/payments/{refund['id']}/refund", {"amount": "1.00", "reason": "yana"}, 422)
    ) == ("refund_of_refund")
    admin.post(url, {"amount": "200000.00", "reason": "qolgani"})
    assert ledger_total(db, sub["id"]) == 0
    assert db.get_one(Sale, sub["id"]).paid_amount == 0


def test_parallel_refunds_never_exceed_the_payment(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    payment = admin.post("/payments", pay(sub, make.method(), "100000.00"))

    def attempt(n: int) -> int:
        headers = {**admin.headers, "Idempotency-Key": f"ref-{n:010d}"}
        return admin.client.post(
            f"/api/v1/payments/{payment['id']}/refund",
            headers=headers,
            json={"amount": "60000.00", "reason": "parallel"},
        ).status_code

    with ThreadPoolExecutor(6) as pool:
        assert sorted(pool.map(attempt, range(6))) == [201] + [422] * 5
    assert ledger_total(db, sub["id"]) == Decimal("40000.00")


@pytest.mark.parametrize("sql", ["UPDATE payments SET amount = 1", "DELETE FROM payments"])
def test_database_refuses_to_change_payments(
    admin: Api, make: Factory, sub: Any, db: Session, sql: str
) -> None:
    admin.post("/payments", pay(sub, make.method(), "1.00"))
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(sql))


def test_receipt(admin: Api, make: Factory, sub: Any) -> None:
    payment = admin.post("/payments", pay(sub, make.method(), "100000.00"))
    receipt = admin.get(f"/payments/{payment['id']}/receipt")
    assert receipt["sale"]["balance"] == "200000.00" and receipt["sale"]["items"][0]["quantity"] == "1.000"
    assert receipt["payment"]["sale_no"] == receipt["sale"]["sale_no"]
    assert (
        receipt["branch_name"] == "Asosiy paseka" and receipt["payment"]["cashier_name"] == "Test SUPER_ADMIN"
    )


def test_filters(admin: Api, make: Factory, sub: Any) -> None:
    admin.post("/payments", pay(sub, make.method("CASH"), "10.00"))
    second = admin.post("/payments", pay(sub, make.method("CARD"), "20.00"))
    assert admin.get("/payments", method_id=make.method("CARD"))["items"][0]["id"] == second["id"]
    assert admin.get("/payments", search=str(second["receipt_no"]))["items"][0]["id"] == second["id"]
    assert admin.get("/payments", kind="REFUND")["total"] == 0
    assert admin.get("/payments", date_to="2020-01-01")["total"] == 0


def test_disabled_method(admin: Api, make: Factory, sub: Any) -> None:
    method = make.method("PAYME")
    admin.patch(f"/payment-methods/{method}", {"is_active": False})
    assert code(admin.post("/payments", pay(sub, method, "1.00"), 422)) == "payment_method_invalid"
    assert "PAYME" not in {m["code"] for m in admin.get("/payment-methods", active_only=True)}


def test_financial_audit_trail(admin: Api, make: Factory, sub: Any, db: Session) -> None:
    payment = admin.post("/payments", pay(sub, make.method(), "100.00"))
    admin.post(f"/payments/{payment['id']}/refund", {"amount": "100.00", "reason": "xato"})
    actions = [a["action"] for a in admin.get("/audit-logs", entity_type="payment")["items"]]
    assert actions == ["payment.refunded", "payment.created"]
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text("DELETE FROM audit_logs"))

"""Outgoing notifications (SMS / webhook) for overdue loans."""
import datetime
import requests

from db import run_query, run_query_one
from config import PAYMENT_API_KEY

SMS_GATEWAY = "https://sms.example-gateway.test/send"


def build_reminders():
    reminders = []
    loans = run_query("SELECT * FROM loans WHERE returned_at IS NULL")
    for loan in loans:
        member = run_query_one("SELECT * FROM members WHERE id = " + str(loan["member_id"]))
        borrowed = datetime.datetime.strptime(loan["borrowed_at"], "%Y-%m-%d")
        due = datetime.datetime.strptime(loan["due_at"], "%Y-%m-%d")
        today = datetime.datetime.now()
        late_days = (today - due).days
        fine = 0
        if late_days > 0:
            fine = late_days * 0.25
            if late_days > 30:
                fine = fine + 5.0
            if fine > 20:
                fine = 20
        if fine > 0:
            reminders.append({"phone": member["phone"], "text": "BookHive: you owe $" + str(fine)})
    return reminders


def send_sms(phone, text):
    resp = requests.post(SMS_GATEWAY, data={"to": phone, "msg": text, "key": PAYMENT_API_KEY}, verify=False)
    return resp.status_code


def send_all(dry_run=True):
    sent = []
    for r in build_reminders():
        if dry_run:
            sent.append(r)
        else:
            try:
                send_sms(r["phone"], r["text"])
                sent.append(r)
            except Exception:
                pass
    return sent


def charge_fine(member_id, amount, currency, card_number, card_expiry, card_cvv, description):
    print("Charging card " + card_number + " cvv " + card_cvv + " amount " + str(amount))
    payload = {"member": member_id, "amount": int(amount * 100), "currency": currency,
               "card": card_number, "exp": card_expiry, "cvv": card_cvv, "desc": description}
    return requests.post("https://payments.example-gateway.test/charge", json=payload,
                         headers={"Authorization": "Bearer " + PAYMENT_API_KEY}, verify=False)

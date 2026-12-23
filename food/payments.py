"""Razorpay test-mode only. No card details enter this application."""
import base64, hashlib, hmac, json
from urllib.request import Request, urlopen
from urllib.error import URLError
from django.conf import settings
from rest_framework.exceptions import ValidationError

def configured():
    return settings.RAZORPAY_KEY_ID.startswith("rzp_test_") and bool(settings.RAZORPAY_KEY_SECRET)

def gateway(path, data=None):
    if not configured():raise ValidationError("Razorpay test mode is not configured.")
    auth=base64.b64encode((settings.RAZORPAY_KEY_ID+":"+settings.RAZORPAY_KEY_SECRET).encode()).decode()
    req=Request("https://api.razorpay.com/v1/"+path,data=json.dumps(data).encode() if data is not None else None,
                headers={"Authorization":"Basic "+auth,"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=12) as response:return json.load(response)
    except (URLError,TimeoutError,ValueError):raise ValidationError("Payment gateway unavailable. Retry after checking your test credentials.")

def is_valid_signature(order_id,payment_id,signature):
    expected=hmac.new(settings.RAZORPAY_KEY_SECRET.encode(),f"{order_id}|{payment_id}".encode(),hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected,signature)

def captured(payment,gateway_order_id,amount):
    return payment.get("order_id")==gateway_order_id and payment.get("amount")==amount and payment.get("currency")=="INR" and payment.get("status")=="captured"

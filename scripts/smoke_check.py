import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, ROOT)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "test1.settings")
import django

django.setup()
from django.test import Client

paths = [
    "/",
    "/accounts/register/",
    "/accounts/login/",
    "/accounts/logout/",
    "/accounts/profile/",
    "/accounts/profile/edit/",
    "/products/",
    "/cart/",
    "/checkout/",
]

def run():
    c = Client()
    c.raise_request_exception = True
    results = {}
    for p in paths:
        try:
            resp = c.get(p)
            results[p] = (resp.status_code, resp.url if getattr(resp, 'url', None) else None)
        except Exception:
            tb = traceback.format_exc()
            results[p] = ("EXCEPTION", tb)
    for p, r in results.items():
        print(p, "->", r)

if __name__ == '__main__':
    run()

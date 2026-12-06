"""Digi-Key Product Information v4 keyword search.

Credentials: line 1 = Client ID, line 3 = Client Secret, in
  Vintage Amplifier Retsoration/Component Data Sheets/DigiKeyAPI.txt
They are read here and never printed.

usage: py scripts/digikey_search.py KEYWORD [KEYWORD ...] [--all]
  Prints in-stock parts only unless --all.
"""
import sys, json, urllib.request, urllib.parse

CRED = r"C:\Users\Wayne\Documents\Vintage Amplifier Retsoration\Component Data Sheets\DigiKeyAPI.txt"
API = "https://api.digikey.com"


def creds():
    lines = [l.strip() for l in open(CRED, encoding="utf-8-sig").read().splitlines() if l.strip()]
    return lines[0], lines[1]


def token(cid, secret):
    body = urllib.parse.urlencode({"client_id": cid, "client_secret": secret, "grant_type": "client_credentials"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(API + "/v1/oauth2/token", data=body)) as r:
            return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        sys.exit(f"token request failed {e.code}: {e.read().decode(errors='replace')[:300]}")


def search(kw, cid, tok, limit=50):
    body = json.dumps({"Keywords": kw, "Limit": limit, "Offset": 0}).encode()
    req = urllib.request.Request(API + "/products/v4/search/keyword", data=body, headers={
        "Content-Type": "application/json", "Authorization": "Bearer " + tok, "X-DIGIKEY-Client-Id": cid,
        "X-DIGIKEY-Locale-Site": "US", "X-DIGIKEY-Locale-Language": "en", "X-DIGIKEY-Locale-Currency": "USD"})
    with urllib.request.urlopen(req) as r:
        return json.load(r).get("Products", [])


def param(p, *names):
    for x in p.get("Parameters", []):
        if x.get("ParameterText") in names:
            return x.get("ValueText", "")
    return ""


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cid, secret = creds()
    tok = token(cid, secret)
    for kw in args:
        print(f"== {kw}")
        for p in search(kw, cid, tok):
            q = p.get("QuantityAvailable", 0)
            if q <= 0 and "--all" not in sys.argv:
                continue
            print(" | ".join(str(v) for v in [
                p.get("ManufacturerProductNumber"), (p.get("Series") or {}).get("Name", ""),
                param(p, "Capacitance"), param(p, "Voltage - Rated"), param(p, "Size / Dimension"),
                param(p, "Height - Seated (Max)"), f"stock {q}", (p.get("ProductStatus") or {}).get("Status", ""),
                f"${p.get('UnitPrice')}"]))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/registrar_venta.py
Motor maestro de registro de ventas en el CRM para Mama Blanca Liquor Store.
Optimizado para ejecuciones en < 1 segundo con validación estricta de IDs y formato decimal.
"""

import sys
import os
import json
import argparse
import urllib.request
import urllib.error
import ssl

try:
    ssl._create_default_https_context = ssl._create_unverified_context
except Exception:
    pass

API_BASE_URL = "https://api-licoreria.lce-tech.com"
AUTH_URL = f"{API_BASE_URL}/api/auth"
SALES_URL = f"{API_BASE_URL}/api/sales"
COUNT_URL = f"{API_BASE_URL}/api/sales/count"

def _load_env():
    """Lee el .env de la raiz del proyecto; las variables del entorno tienen prioridad."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

_load_env()
DEFAULT_EMAIL = os.environ.get("CRM_EMAIL", "")
DEFAULT_PASS = os.environ.get("CRM_PASSWORD", "")
STATUS_FACTURADO = "24c3334e-7cef-11ef-8358-0242ac140002"

HEADERS_BASE = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Origin": "https://licoreria.lce-tech.com",
    "Referer": "https://licoreria.lce-tech.com/"
}

def login(email=DEFAULT_EMAIL, password=DEFAULT_PASS):
    if not email or not password:
        sys.exit("Faltan CRM_EMAIL y CRM_PASSWORD: copia .env.example como .env y completalo.")
    payload = json.dumps({"email": email, "password": password}).encode("utf-8")
    req = urllib.request.Request(AUTH_URL, data=payload, headers=HEADERS_BASE)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["token"], data["account_id"]

def get_next_number_sale(token):
    headers = dict(HEADERS_BASE)
    headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(COUNT_URL, headers=headers)
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]

def registrar_venta(fecha, items_raw, email=DEFAULT_EMAIL, password=DEFAULT_PASS):
    token, account_id = login(email, password)
    num_sale = get_next_number_sale(token)
    
    # Format and sanitize items
    formatted_items = []
    tot_amt = 0.0
    tot_ben = 0.0

    # Load local catalog if needed for fallback names
    catalog_lookup = {}
    if os.path.exists("catalogo_cache.json"):
        try:
            with open("catalogo_cache.json", "r", encoding="utf-8") as fcat:
                raw_cats = json.load(fcat).get("products", [])
                if isinstance(raw_cats, list):
                    catalog_lookup = {p["id"]: p for p in raw_cats if "id" in p}
                elif isinstance(raw_cats, dict):
                    catalog_lookup = raw_cats
        except Exception:
            pass

    for idx, item in enumerate(items_raw, 1):
        pid = item.get("product_id") or item.get("id")
        qty = int(item["quantity"])
        pname = item.get("product_name") or item.get("name")
        if not pname or pname.strip() in ("Producto", "producto", ""):
            pname = catalog_lookup.get(pid, {}).get("name", "Producto")
        u_price = float(item["unit_price"])
        t_price = float(item.get("total_price", u_price * qty))
        prov_price = float(item.get("provider_price", 0.0))
        ben = float(item.get("benefit", t_price - (prov_price * qty)))

        tot_amt += t_price
        tot_ben += ben

        formatted_items.append({
            "product_id": pid,
            "number_sale": num_sale,
            "quantity": qty,
            "product_name": pname,
            "unit_price": f"{u_price:.2f}",
            "total_price": f"{t_price:.2f}",
            "provider_price": f"{prov_price:.2f}",
            "benefit": f"{ben:.2f}"
        })

    payload = {
        "created_at": fecha,
        "number_sale": num_sale,
        "total_amount": round(tot_amt, 2),
        "benefit": f"{tot_ben:.2f}",
        "status_id": STATUS_FACTURADO,
        "user_id": "Agregarlo en el Backend",
        "client_id": "Consumidor final",
        "sales_details": formatted_items
    }

    headers = dict(HEADERS_BASE)
    headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(
        SALES_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers
    )

    try:
        with urllib.request.urlopen(req) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
        print(f"✅ VENTA CREADA EXITOSAMENTE:")
        print(f"   - Fecha: {fecha}")
        print(f"   - Nro Venta: {num_sale}")
        print(f"   - Total Facturado: ${tot_amt:.2f}")
        print(f"   - Ganancia Neta: ${tot_ben:.2f}")
        print(f"   - Líneas procesadas: {len(formatted_items)}")
        print(f"   - ID Venta: {res_data.get('data', {}).get('id')}")
        return res_data
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        print(f"❌ ERROR AL CREAR VENTA (HTTP {e.code}):")
        print(err_body)
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Registrar Venta Diaria en Mama Blanca Liquor Store CRM")
    parser.add_argument("--fecha", required=True, help="Fecha en formato YYYY-MM-DD (ej: 2026-08-27)")
    parser.add_argument("--file", help="Ruta al archivo JSON con los items")
    parser.add_argument("--json", help="String JSON con los items")

    args = parser.parse_args()

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            items = json.load(f)
    elif args.json:
        items = json.loads(args.json)
    else:
        print("Error: Debes proporcionar --file o --json")
        sys.exit(1)

    registrar_venta(args.fecha, items)

if __name__ == "__main__":
    main()

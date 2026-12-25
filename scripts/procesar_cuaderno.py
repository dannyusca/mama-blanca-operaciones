#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/procesar_cuaderno.py
Motor maestro de procesamiento de notas de venta manuscritas para Mama Blanca Liquor Store.
Realiza en un solo paso (<1 segundo):
  1. Matching inteligente con catálogo fresco (catalogo_cache.json) y diccionario_alias.json.
  2. Desambiguación automática por precio unitario cuando hay productos homónimos (ej. Coca Cola 1L vs 3L).
  3. Consolidación de productos repetidos.
  4. Generación de tmp/venta_YYYY-MM-DD.json (esquema exacto para registrar_venta.py).
  5. Generación de tmp/horas_YYYY-MM-DD.json (esquema exacto para registrar_horas.py).
  6. Ejecución del --dry-run horario.
  7. Presentación de la tabla de verificación estándar en Markdown.
"""

import sys
import os
import re
import json
import argparse
import subprocess
from decimal import Decimal, ROUND_HALF_UP

SALDO_A_FAVOR_ID = "80f54333-f849-40e5-911d-c1253dd8d366"

def normalize_text(text):
    if not text:
        return ""
    t = text.lower().strip()
    t = re.sub(r'[áàäâ]', 'a', t)
    t = re.sub(r'[éèëê]', 'e', t)
    t = re.sub(r'[íìïî]', 'i', t)
    t = re.sub(r'[óòöô]', 'o', t)
    t = re.sub(r'[úùüû]', 'u', t)
    t = re.sub(r'[ñ]', 'n', t)
    t = re.sub(r'[^a-z0-9\s\.\/]', ' ', t)
    return ' '.join(t.split())

def load_catalog_and_aliases():
    catalog_path = "catalogo_cache.json"
    alias_path = "diccionario_alias.json"
    
    if not os.path.exists(catalog_path):
        raise FileNotFoundError(f"No se encontró {catalog_path}. Ejecuta la sincronización fresca de MySQL primero.")

    with open(catalog_path, "r", encoding="utf-8") as f:
        raw_cat = json.load(f)

    if isinstance(raw_cat, list):
        products = raw_cat
    elif isinstance(raw_cat, dict) and "products" in raw_cat:
        if isinstance(raw_cat["products"], list):
            products = raw_cat["products"]
        elif isinstance(raw_cat["products"], dict):
            products = list(raw_cat["products"].values())
        else:
            products = []
    elif isinstance(raw_cat, dict):
        products = list(raw_cat.values())
    else:
        products = []

    # Map by ID and by normalized name (grouping lists of products for homonyms)
    catalog_by_id = {p["id"]: p for p in products if "id" in p and not p.get("disabled", 0)}
    catalog_by_name = {}
    for p in catalog_by_id.values():
        norm_name = normalize_text(p["name"])
        if norm_name not in catalog_by_name:
            catalog_by_name[norm_name] = []
        catalog_by_name[norm_name].append(p)

    # Load aliases
    alias_map = {}
    if os.path.exists(alias_path):
        with open(alias_path, "r", encoding="utf-8") as f:
            raw_alias = json.load(f)
            # 1. products dict
            if "productos" in raw_alias and isinstance(raw_alias["productos"], dict):
                for pid, info in raw_alias["productos"].items():
                    if pid in catalog_by_id:
                        for a in info.get("alias", []):
                            a_norm = normalize_text(a)
                            if a_norm not in alias_map:
                                alias_map[a_norm] = []
                            alias_map[a_norm].append(catalog_by_id[pid])
            # 2. direct flat alias
            for k, v in raw_alias.items():
                if k in ("_descripcion", "_version", "productos"):
                    continue
                k_norm = normalize_text(k)
                if k_norm not in alias_map:
                    alias_map[k_norm] = []
                if isinstance(v, str):
                    if v in catalog_by_id:
                        alias_map[k_norm].append(catalog_by_id[v])
                    else:
                        v_norm = normalize_text(v)
                        if v_norm in catalog_by_name:
                            alias_map[k_norm].extend(catalog_by_name[v_norm])

    return catalog_by_id, catalog_by_name, alias_map

def pick_closest_by_price(candidates, target_price):
    if not candidates:
        return None
    if len(candidates) == 1 or target_price is None or target_price <= 0:
        return candidates[0]
    return min(candidates, key=lambda p: abs(float(p.get("price_public", 0.0)) - float(target_price)))

# Gaseosas que en el cuaderno tambien se anotan como "cola ..." y no son Coca-Cola
OTRAS_COLAS = ("seven", "7 up", "fanta", "sprit", "spray", "fiora", "inca", "inka", "quintuple",
               "chointuple", "gallito", "pepsi", "tropical", "cavi")
# Aguas con marca o sabor propio: "agua pequena" a secas es Cielo, pero estas no
OTRAS_AGUAS = ("dasani", "tesalia", "guitig", "schweppes", "pura", "pure", "limon", "toronja", "mandarina")

def find_product(text, unit_price, catalog_by_id, catalog_by_name, alias_map):
    norm = normalize_text(text)
    es_six = "six" in norm or "sitpak" in norm
    es_media = "1/2" in norm or "media " in norm or "medio " in norm

    # 1. Specific Mama Blanca notebook pattern heuristics (top priority for notebooks)
    # Saldo a favor
    if "saldo a favor" in norm or "favor" in norm or "d. favor" in norm:
        if SALDO_A_FAVOR_ID in catalog_by_id:
            return catalog_by_id[SALDO_A_FAVOR_ID], "Regla Saldo a favor"

    # Cubata roja -> Guaraná
    if "cubata" in norm and ("roja" in norm or "guarana" in norm):
        for p in catalog_by_id.values():
            if "cubata guarana" in normalize_text(p["name"]):
                return p, "Regla Cubata Guaraná"

    # Coca Cola: zero / litro / 1.35L / 3L / 500ml / 300ml. La palabra completa evita "chocolate" o "colada".
    if re.search(r'\b(cocacolas?|cocas?|colas?)\b', norm) and not any(m in norm for m in OTRAS_COLAS):
        if "zero" in norm or "sin azuc" in norm:
            if "500" in norm or "mediana" in norm or "medio litro" in norm:
                for p in catalog_by_id.values():
                    if p["name"].strip() == "CocaCola Sin azucar zero":
                        return p, "Regla Coca Cola Zero 500ml"
            elif unit_price is not None and unit_price > 0:
                candidates = [p for p in catalog_by_id.values()
                              if re.match(r'coca ?cola (zero )?sin azucar', normalize_text(p["name"]))]
                if candidates:
                    return pick_closest_by_price(candidates, unit_price), "Regla Coca Cola Zero (por precio)"
        elif "300" in norm:
            for p in catalog_by_id.values():
                if "cocacola negra pequena" in normalize_text(p["name"]):
                    return p, "Regla Coca Cola 300ml"
        elif "500" in norm or "medio litro" in norm:
            for p in catalog_by_id.values():
                if "cocacola mediana" in normalize_text(p["name"]):
                    return p, "Regla Coca Cola 500ml"
        elif "lata" not in norm and ("litro" in norm or "1l" in norm or "1.35" in norm
                                     or (unit_price is not None and 1.10 <= unit_price <= 1.30)):
            # Las de 1L, 1.35L y 3L se llaman igual en el catalogo: el precio escrito las distingue
            candidates = [p for p in catalog_by_id.values() if p["name"].strip() == "CocaCola Negra Original"]
            if candidates:
                ref = unit_price if unit_price else (1.60 if "1.35" in norm else 3.30 if re.search(r'\b3 ?l', norm) else 1.20)
                return pick_closest_by_price(candidates, ref), "Regla Coca Cola Litro / 1.35L / 3L"

    # Otras gaseosas que se anotan como "cola ..." (nombre normalizado exacto del catalogo)
    gaseosa = None
    if "lata" not in norm:
        if "fanta" in norm and ("300" in norm or "personal" in norm):
            gaseosa = "cocacola fanta personal"
        elif "fanta" in norm and "uva" in norm and ("1.35" in norm or (unit_price or 0) >= 1.00):
            gaseosa = "fanta uva 1.35l"
        elif "quintuple" in norm and ("litro" in norm or "grande" in norm):
            gaseosa = "quintuple grande sabor a pina / uva"
        elif "sprit" in norm or "cola spray" in norm:
            gaseosa = "cocacola sprite"
        elif "fiora" in norm and (unit_price or 0) >= 1.10:
            gaseosa = "cocalcola fioravanti fresa"
    if gaseosa in catalog_by_name:
        return catalog_by_name[gaseosa][0], "Regla otras gaseosas"

    # Lark
    if norm in ("lark", "cigarrillo lark", "cigarrillos lark", "1 lark", "2 lark"):
        for p in catalog_by_id.values():
            if p["name"].strip() == "Lark":
                return p, "Regla Lark suelto"
    if ("1/2" in norm and "lark" in norm) or "media lark" in norm or "media de lark" in norm:
        for p in catalog_by_id.values():
            if "media de lark" in p["name"].lower():
                return p, "Regla Media de Lark"
    if ("entera" in norm and "lark" in norm) or "caja de lark" in norm:
        for p in catalog_by_id.values():
            if "entera de lark" in p["name"].lower():
                return p, "Regla Entera de Lark"

    # 220V
    if "220" in norm or "2.20" in norm:
        if "grande" in norm or (unit_price is not None and unit_price >= 1.00):
            for p in catalog_by_id.values():
                if p["name"].strip() == "220V Storm":
                    return p, "Regla 220V Grande"
        else:
            for p in catalog_by_id.values():
                if "220v storm pequeno" in normalize_text(p["name"]):
                    return p, "Regla 220V Pequeño"

    # Heineken
    if "heinek" in norm and not es_six:
        if "269" in norm or (unit_price is not None and unit_price <= 1.20):
            for p in catalog_by_id.values():
                if p["name"].strip() == "Heineken Enlatada":
                    return p, "Regla Heineken 269ml"
        elif "grande" in norm or "473" in norm or (unit_price is not None and unit_price >= 1.80):
            for p in catalog_by_id.values():
                if "heineken enlatada grande" in normalize_text(p["name"]):
                    return p, "Regla Heineken Grande"

    # Pilsener en lata (la de 355ml y la de 473ml se distinguen por el precio escrito)
    if "pilsener" in norm and "lata" in norm and "269" not in norm and not es_six:
        if "light" in norm:
            for p in catalog_by_id.values():
                if normalize_text(p["name"]).startswith("pilsener light enlatada individual"):
                    return p, "Regla Pilsener Light lata"
        candidates = [p for p in catalog_by_id.values()
                      if normalize_text(p["name"]) in ("pilsener enlatada individual pequena", "pilsener enlatada individual mediana")
                      and float(p.get("price_public", 0)) > 1.00]
        if candidates and (unit_price or "473" in norm or "355" in norm):
            return pick_closest_by_price(candidates, unit_price or (1.50 if "473" in norm else 1.10)), "Regla Pilsener lata (por precio)"

    # Pilsener litro
    if "pilsener" in norm and "lata" not in norm and not es_six and ("litro" in norm or "grande" in norm or "1l" in norm or "1 litro" in norm):
        if "con botella" in norm or "c/b" in norm or (unit_price is not None and unit_price >= 2.90):
            for p in catalog_by_id.values():
                if p["name"].strip() == "Cerveza Pilsener con botella":
                    return p, "Regla Pilsener con botella"
        else:
            for p in catalog_by_id.values():
                if p["name"].strip() == "Cerveza Pilsener sin botella":
                    return p, "Regla Pilsener sin botella"

    # Club lata 473ml
    if "club" in norm and "473" in norm and not es_six:
        for p in catalog_by_id.values():
            if normalize_text(p["name"]) == "club enlatada individual grande":
                return p, "Regla Club lata 473ml"

    # Club litro
    if "club" in norm and "lata" not in norm and not es_six and ("litro" in norm or "grande" in norm or "1l" in norm or "1 litro" in norm):
        if "con botella" in norm or "c/b" in norm or (unit_price is not None and unit_price >= 3.00):
            for p in catalog_by_id.values():
                if p["name"].strip() == "Cerveza club con botella":
                    return p, "Regla Club con botella"
        else:
            for p in catalog_by_id.values():
                if p["name"].strip() == "Cerveza club sin botella":
                    return p, "Regla Club sin botella"

    # Pepsi
    if "pepsi" in norm:
        if "2" in norm and ("litro" in norm or "l" in norm):
            for p in catalog_by_id.values():
                if "pepsi 2 litros" in normalize_text(p["name"]):
                    return p, "Regla Pepsi 2L"
        elif "pequena" in norm or "personal" in norm or (unit_price is not None and unit_price <= 0.35):
            for p in catalog_by_id.values():
                if "pepsi pequena" in normalize_text(p["name"]):
                    return p, "Regla Pepsi Pequeña"
        elif "litro" in norm or (unit_price is not None and unit_price <= 0.60):
            for p in catalog_by_id.values():
                if p["name"].strip() == "Pepsi":
                    return p, "Regla Pepsi Litro"

    # Club lata 355ml (priorizar MUNDIAL si tiene stock)
    if "club" in norm and "lata" in norm and "355" in norm and "platin" not in norm and not es_six:
        mundial = [p for p in catalog_by_id.values() if p["name"].strip() == "MUNDIAL - CLUB ENLATADA individual mediana" and float(p.get("stock", 0)) > 0]
        if mundial:
            return mundial[0], "Regla Club 355ml (MUNDIAL con stock)"
        normal = [p for p in catalog_by_id.values() if p["name"].strip() == "CLUB ENLATADA individual mediana"]
        if normal:
            return normal[0], "Regla Club 355ml"

    # Detodito ($1.00 Papas Mixtas vs $2.00 Detodito)
    if "detodito" in norm or "de todito" in norm:
        if unit_price is not None and unit_price <= 1.20:
            for p in catalog_by_id.values():
                if "papas mixtas" in normalize_text(p["name"]):
                    return p, "Regla Detodito $1.00 (Papas Mixtas)"
        elif unit_price is not None and unit_price >= 1.50:
            for p in catalog_by_id.values():
                if "detodito natural" in normalize_text(p["name"]):
                    return p, "Regla Detodito $2.00"

    # Switch azul por precio ($3.00 = Switch Normal AZUL Bongo Bongo aunque diga 'pequeño')
    if "switch" in norm and "azul" in norm and unit_price is not None and 2.50 <= unit_price <= 3.30:
        for p in catalog_by_id.values():
            if "switch normal azul" in normalize_text(p["name"]):
                return p, "Regla Switch Normal Azul ($3.00)"

    # Agua
    if "agua" in norm or "dboa" in norm or "dgua" in norm or "d6va" in norm:
        if "dasani" in norm and "gas" not in norm and "limon" not in norm and "pack" not in norm:
            if "galon" in norm or "botellon" in norm:
                for p in catalog_by_id.values():
                    if "agua dasani grande de galon" in normalize_text(p["name"]):
                        return p, "Regla Agua Dasani Galón"
            elif "grande" in norm or "litro" in norm or (unit_price is not None and unit_price >= 0.80):
                for p in catalog_by_id.values():
                    if normalize_text(p["name"]) == "agua dasani":
                        return p, "Regla Agua Dasani Grande"
            elif "pequen" in norm or (unit_price is not None and unit_price > 0):
                for p in catalog_by_id.values():
                    if normalize_text(p["name"]) == "agua dasani pequena":
                        return p, "Regla Agua Dasani Pequeña"
        elif "cielo" in norm and ("limon" in norm or "toronja" in norm):
            sabor = "limonada" if "limon" in norm else "toronja"
            for p in catalog_by_id.values():
                if f"agua cielo {sabor}" in normalize_text(p["name"]):
                    return p, f"Regla Agua Cielo {sabor.capitalize()}"
        elif "cielo" in norm:
            if "pequena" in norm or "pequeno" in norm or (unit_price is not None and unit_price == 0.40):
                for p in catalog_by_id.values():
                    if "agua cielo pequena" in normalize_text(p["name"]):
                        return p, "Regla Agua Cielo Pequeña"
            else:
                for p in catalog_by_id.values():
                    if p["name"].strip() == "Agua Cielo":
                        return p, "Regla Agua Cielo Sin Sabor"
        elif "pura" in norm and "agua pure water" in catalog_by_name:
            return catalog_by_name["agua pure water"][0], "Regla Agua Pure Water"
        elif not any(m in norm for m in OTRAS_AGUAS) and ("pequena" in norm or (unit_price is not None and unit_price == 0.40)):
            for p in catalog_by_id.values():
                if "agua cielo pequena" in normalize_text(p["name"]):
                    return p, "Regla Agua Cielo Pequeña"

    # Halls
    if "barra" in norm and "halls" in norm:
        for p in catalog_by_id.values():
            if "halls en barra" in normalize_text(p["name"]):
                return p, "Regla Halls en Barra"
    elif "halls" in norm and (unit_price is None or unit_price <= 0.20):
        for p in catalog_by_id.values():
            if "halls surtidos" in normalize_text(p["name"]):
                return p, "Regla Halls Surtidos"

    # Platillos y monedas de chocolate
    if "moneda" in norm and "chocolate en moneda" in catalog_by_name:
        return catalog_by_name["chocolate en moneda"][0], "Regla Moneda Chocolate"
    if "platillo" in norm and "moneda" not in norm:
        for p in catalog_by_id.values():
            if p["name"].strip() == "Chocolate en platito PLATILLO":
                return p, "Regla Platillo Chocolate"

    # Marlboro
    if "marlboro" in norm or "malboro" in norm:
        if es_media or "entera" in norm:
            tipo = "media" if es_media else "entera"
            sabor = next((x for x in ("sandia", "rojo", "blanco", "doble") if x in norm), None)
            for p in catalog_by_id.values():
                pn = normalize_text(p["name"])
                if sabor and "marlboro" in pn and tipo in pn and sabor in pn and (sabor != "doble" or "sandia" not in pn):
                    return p, f"Regla {tipo.capitalize()} de Marlboro"
        elif "sandia" in norm:
            for p in catalog_by_id.values():
                if "marlboro fusion sandia" in normalize_text(p["name"]) and "media" not in normalize_text(p["name"]):
                    return p, "Regla Marlboro Sandia"
        elif "doble" in norm:
            for p in catalog_by_id.values():
                if "marlboro fusion doble" in normalize_text(p["name"]) and "media" not in normalize_text(p["name"]):
                    return p, "Regla Marlboro Doble Capsula"
        elif "rojo" in norm:
            for p in catalog_by_id.values():
                if "marlboro rojo" in normalize_text(p["name"]):
                    return p, "Regla Marlboro Rojo"

    # Carnival
    if "carnival" in norm:
        if "entera" in norm:
            if "mango" in norm:
                for p in catalog_by_id.values():
                    if "caja entera" in normalize_text(p["name"]) and "carnival" in normalize_text(p["name"]) and "mango" in normalize_text(p["name"]):
                        return p, "Regla Entera Carnival Mango"
            if "sandia" in norm:
                for p in catalog_by_id.values():
                    pn = normalize_text(p["name"])
                    if "caja entera" in pn and "carnival" in pn and "sandia" in pn:
                        return p, "Regla Entera Carnival Sandia"
            for p in catalog_by_id.values():
                if "caja entera de cigarrillo carnival" in normalize_text(p["name"]):
                    return p, "Regla Entera Carnival"
        elif "1/2" in norm or "media" in norm:
            if "mango" in norm:
                for p in catalog_by_id.values():
                    if "media caja" in normalize_text(p["name"]) and "carnival" in normalize_text(p["name"]) and "mango" in normalize_text(p["name"]):
                        return p, "Regla Media Carnival Mango"
            quiere_sandia = "sandia" in norm
            for p in catalog_by_id.values():
                pn = normalize_text(p["name"])
                if "media caja de cigarrillos carnival" in pn and "mango" not in pn and ("sandia" in pn) == quiere_sandia:
                    return p, "Regla Media Carnival"
        elif "sandia" in norm:
            for p in catalog_by_id.values():
                pn = normalize_text(p["name"])
                if "cigarrillo carnival doble capsula sandia" in pn and "media" not in pn and "entera" not in pn:
                    return p, "Regla Carnival Sandia"
        elif "mango" in norm:
            for p in catalog_by_id.values():
                pn = normalize_text(p["name"])
                if "cigarrillo carnival doble capsula mango" in pn and "media" not in pn and "entera" not in pn:
                    return p, "Regla Carnival Mango"
        else:
            for p in catalog_by_id.values():
                pn = normalize_text(p["name"])
                if "cigarrillo carnival doble capsula" in pn and "sandia" not in pn and "mango" not in pn and "media" not in pn and "entera" not in pn:
                    return p, "Regla Carnival suelto"

    # 2. Direct alias match with price disambiguation
    if norm in alias_map:
        candidates = alias_map[norm]
        chosen = pick_closest_by_price(candidates, unit_price)
        return chosen, "Alias directo"

    # 3. Direct catalog exact match with price disambiguation
    if norm in catalog_by_name:
        candidates = catalog_by_name[norm]
        chosen = pick_closest_by_price(candidates, unit_price)
        return chosen, "Nombre exacto"

    # 4. Partial / containment search in aliases
    for a_text, prods in alias_map.items():
        if len(a_text) >= 4 and (a_text in norm or norm in a_text):
            return pick_closest_by_price(prods, unit_price), f"Coincidencia alias ({a_text})"

    # Token match in catalog names
    words = [w for w in norm.split() if len(w) > 2]
    best_matches = []
    best_score = 0
    for p_norm, p_list in catalog_by_name.items():
        score = sum(1 for w in words if w in p_norm)
        if score > best_score and score >= len(words) * 0.7:
            best_score = score
            best_matches = p_list

    if best_matches:
        return pick_closest_by_price(best_matches, unit_price), "Coincidencia por palabras clave"

    return None, "No encontrado"

def procesar_cuaderno(fecha, raw_items, primer_periodo="am"):
    catalog_by_id, catalog_by_name, alias_map = load_catalog_and_aliases()

    processed_lines = []
    horas_lines = []

    for item in raw_items:
        n = item.get("n", len(processed_lines) + 1)
        cant = item.get("cant", 1)
        texto = item.get("texto", "").strip()
        p_unit = item.get("precio")
        hora = item.get("hora")
        nota = item.get("nota")
        pid_override = item.get("producto_id")

        if pid_override and pid_override in catalog_by_id:
            prod = catalog_by_id[pid_override]
            match_type = "ID directo especificado"
        else:
            prod, match_type = find_product(texto, p_unit, catalog_by_id, catalog_by_name, alias_map)

        if not prod:
            print(f"⚠️ ADVERTENCIA: No se pudo identificar el producto para la línea {n}: '{texto}'")
            continue

        # If unit price was not specified in the notebook, fallback to catalog price_public
        if p_unit is None or p_unit <= 0:
            p_unit = float(prod.get("price_public", 0.0))
            if not nota:
                nota = f"Precio catálogo (${p_unit:.2f})"
            else:
                nota += f"; Precio catálogo (${p_unit:.2f})"

        subtotal = round(cant * p_unit, 2)

        # Provider cost & benefit
        if prod["id"] == SALDO_A_FAVOR_ID:
            cost_unit = 0.0
            cost_prov = 0.0
            benefit = subtotal
        else:
            cost_unit = float(prod.get("price_provider", 0.0))
            cost_prov = round(cant * cost_unit, 2)
            benefit = round(subtotal - cost_prov, 2)

        duda = item.get("duda") or ("" if match_type != "No encontrado" else "Producto no identificado")
        if item.get("estado"):
            duda = item.get("estado")

        processed_lines.append({
            "n": n,
            "anotacion": f"{cant} {texto}" if not texto.startswith(str(cant)) else texto,
            "raw_text": texto,
            "product_id": prod["id"],
            "product_name": prod["name"],
            "cant": cant,
            "unit_price": p_unit,
            "subtotal": subtotal,
            "cost_unit": cost_unit,
            "cost_prov": cost_prov,
            "benefit": benefit,
            "hora": hora,
            "nota": nota or "",
            "duda": duda,
            "match_type": match_type
        })

        horas_lines.append({
            "n": n,
            "cantidad": cant,
            "monto": float(subtotal),
            "hora": hora
        })

    # Consolidate by (product_id, unit_price), grouping all Saldo a favor into 1 entry
    consolidated = {}
    for pl in processed_lines:
        if pl["product_id"] == SALDO_A_FAVOR_ID:
            key = (SALDO_A_FAVOR_ID, "SALDO")
        else:
            key = (pl["product_id"], pl["unit_price"])
        if key not in consolidated:
            consolidated[key] = {
                "product_id": pl["product_id"],
                "product_name": pl["product_name"],
                "anotaciones": [],
                "quantity": 0,
                "unit_price": 0.0 if pl["product_id"] == SALDO_A_FAVOR_ID else pl["unit_price"],
                "subtotal": 0.0,
                "cost_unit": pl["cost_unit"],
                "notes": [],
                "dudas": []
            }
        consolidated[key]["quantity"] += (1 if pl["product_id"] == SALDO_A_FAVOR_ID else pl["cant"])
        consolidated[key]["subtotal"] += pl["subtotal"]
        consolidated[key]["anotaciones"].append(f"{pl['anotacion']} (${pl['unit_price']:.2f})" if pl["product_id"] == SALDO_A_FAVOR_ID else pl["anotacion"])
        if pl["nota"] and pl["nota"] not in consolidated[key]["notes"]:
            consolidated[key]["notes"].append(pl["nota"])
        if pl.get("duda") and pl["duda"] not in consolidated[key]["dudas"]:
            consolidated[key]["dudas"].append(pl["duda"])

    # Prepare venta list for API
    venta_payload = []
    tot_subtotal = 0.0
    tot_cost = 0.0
    tot_benefit = 0.0

    table_rows = []
    for idx, ((pid, u_price_key), c_item) in enumerate(consolidated.items(), 1):
        if pid == SALDO_A_FAVOR_ID:
            q = 1
            t_subtotal = round(c_item["subtotal"], 2)
            u_price = t_subtotal
            t_cost = 0.0
            t_ben = t_subtotal
            cost_u = 0.0
        else:
            q = c_item["quantity"]
            u_price = c_item["unit_price"]
            t_subtotal = round(q * u_price, 2)
            cost_u = c_item["cost_unit"]
            t_cost = round(q * cost_u, 2)
            t_ben = round(t_subtotal - t_cost, 2)

        tot_subtotal += t_subtotal
        tot_cost += t_cost
        tot_benefit += t_ben

        venta_payload.append({
            "product_id": pid,
            "product_name": c_item["product_name"],
            "quantity": q,
            "unit_price": u_price,
            "total_price": t_subtotal,
            "provider_price": cost_u,
            "benefit": t_ben
        })

        anot_str = " + ".join(c_item["anotaciones"])
        note_str = f" *({'; '.join(c_item['notes'])})*" if c_item["notes"] else ""
        if c_item.get("dudas"):
            estado_str = f"⚠️ Verificar ({'; '.join(c_item['dudas'])}){note_str}"
        else:
            estado_str = f"✅ Seguro{note_str}"

        table_rows.append(
            f"| {idx} | {anot_str} | {c_item['product_name']} | {q} | ${u_price:.2f} | ${t_subtotal:.2f} | ${t_cost:.2f} | ${t_ben:.2f} | {estado_str} |"
        )

    # Save tmp files
    os.makedirs("tmp", exist_ok=True)
    venta_file = f"tmp/venta_{fecha}.json"
    horas_file = f"tmp/horas_{fecha}.json"

    with open(venta_file, "w", encoding="utf-8") as f:
        json.dump(venta_payload, f, indent=2)

    horas_payload = {
        "jornada": fecha,
        "primer_periodo": primer_periodo,
        "lineas": horas_lines
    }
    with open(horas_file, "w", encoding="utf-8") as f:
        json.dump(horas_payload, f, indent=2)

    # Print Table
    print(f"\n### 📊 Tabla de Verificación de Ventas: {fecha}\n")
    print("| # | Anotación en Cuaderno ✍️ | Producto Identificado en Sistema 🏷️ | Cant. | P. Venta Unit. | Subtotal | Costo Prov. | Tu Ganancia | Estado |")
    print("|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|")
    for r in table_rows:
        print(r)

    margin = (tot_benefit / tot_subtotal * 100) if tot_subtotal > 0 else 0.0
    print("\n---")
    print("### 💵 Resumen Financiero")
    print(f"* **Total Venta Bruta:** **${tot_subtotal:.2f}**")
    print(f"* **Costo Total Proveedor:** **${tot_cost:.2f}**")
    print(f"* **Ganancia Neta:** **${tot_benefit:.2f}**")
    print(f"* **Margen de Ganancia:** **{margin:.1f}%**")
    print(f"* **Archivos generados:** `{venta_file}` y `{horas_file}`")

    # Run dry-run for horas
    has_horas = any(hl.get("hora") for hl in horas_lines)
    if has_horas and os.path.exists("scripts/registrar_horas.py"):
        print("\n---")
        print("### ⏱️ Simulación de Ventas por Hora (`--dry-run`)\n")
        res = subprocess.run(
            ["python3", "scripts/registrar_horas.py", "--file", horas_file, "--dry-run"],
            capture_output=True, text=True
        )
        print("```text")
        print(res.stdout.strip())
        if res.stderr:
            print(res.stderr.strip())
        print("```")

    print("\n✅ Archivos listos para enviar tras visto bueno del usuario.")
    return venta_file, horas_file

def buscar_productos(query):
    catalog_by_id, _, _ = load_catalog_and_aliases()
    q_norm = normalize_text(query)
    matches = [p for p in catalog_by_id.values() if q_norm in normalize_text(p["name"])]
    if not matches:
        print(f"Sin coincidencias para '{query}'")
        return
    for m in sorted(matches, key=lambda x: x["name"]):
        print(f"{m['id']} | {m['name']} | pub:{m.get('price_public')} | prov:{m.get('price_provider')} | stk:{m.get('stock')}")

def main():
    parser = argparse.ArgumentParser(description="Procesar cuaderno de ventas diarias para Mama Blanca Liquor Store")
    parser.add_argument("--fecha", help="Fecha YYYY-MM-DD")
    parser.add_argument("--input", help="Ruta al archivo JSON con las líneas transcritas")
    parser.add_argument("--periodo", default="am", choices=["am", "pm"], help="Primer período del día (am o pm)")
    parser.add_argument("--buscar", help="Buscar productos activos en catalogo_cache.json por texto")
    args = parser.parse_args()

    if args.buscar:
        buscar_productos(args.buscar)
        return

    if not args.fecha or not args.input:
        parser.error("--fecha y --input son requeridos (a menos que uses --buscar)")

    with open(args.input, "r", encoding="utf-8") as f:
        raw_items = json.load(f)

    procesar_cuaderno(args.fecha, raw_items, args.periodo)

if __name__ == "__main__":
    main()

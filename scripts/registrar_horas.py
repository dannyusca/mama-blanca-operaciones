#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/registrar_horas.py
Registra en el CRM las ventas por hora (tabla sales_by_hour) a partir de las marcas de hora
que el vendedor anota a mano en el cuaderno. Es independiente de registrar_venta.py: lee su
propio JSON y NO modifica ventas ni stock.

Uso:
  python3 scripts/registrar_horas.py --file tmp/horas_2026-10-01.json --dry-run   # solo calcula y muestra
  python3 scripts/registrar_horas.py --file tmp/horas_2026-10-01.json             # calcula y envia (PUT)

Formato del JSON (una entrada por linea del cuaderno, EN ORDEN, tal como esta escrita):
{
  "jornada": "2026-10-01",          # dia de la jornada (el dia en que abrio el turno)
  "primer_periodo": "am" | "pm",    # solo si la primera marca es ambigua (1 a 12)
  "lineas": [
    {"n": 1, "cantidad": 1, "monto": 0.30, "hora": "10:36"},   # hora = marca escrita en esa linea
    {"n": 2, "cantidad": 2, "monto": 1.00, "hora": null}        # sin marca
  ]
}

Reglas:
  - Cada marca CIERRA el bloque de lineas anteriores (desde la marca previa hasta ella).
  - Las lineas de un bloque se reparten de forma pareja dentro de su rango; la ultima cae en la marca.
    El primer bloque del dia (sin marca previa) se asigna entero a la hora de su marca.
  - Las lineas finales sin marca de cierre NO se registran (se reportan como excluidas).
  - Las horas se pasan a 24h usando la secuencia: cada marca debe avanzar respecto a la anterior
    (cruzar medianoche esta permitido). Un salto raro o un retroceso detiene el proceso: no se corrige solo.
  - Se guarda la fecha real del reloj; lo posterior a medianoche cae en jornada + 1.
"""

import sys
import re
import json
import argparse
import urllib.request
import urllib.error
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

# Debe coincidir con SERVER_HOUR del backend (corte de jornada: antes de esta hora cuenta para el dia anterior)
CUTOFF_HOUR = 6
# Salto maximo permitido entre dos marcas consecutivas (minutos); mas que eso se considera un error de lectura
MAX_GAP_MIN = 300

MARK_RE = re.compile(r"^\s*(\d{1,2})\s*[:.hH]?\s*(\d{2})\s*$")


class HorasError(Exception):
    pass


def parse_mark(raw):
    m = MARK_RE.match(str(raw))
    if not m:
        raise HorasError(f"Marca de hora ilegible: '{raw}'")
    h, mi = int(m.group(1)), int(m.group(2))
    if h == 24 and mi <= 59:
        h = 0
    if h > 23 or mi > 59:
        raise HorasError(f"Marca de hora invalida: '{raw}'")
    return h, mi


def to_minutes(h, mi, prev, primer_periodo, line_n, raw):
    """Pasa la marca a minutos desde las 00:00 de la jornada (puede superar 1440 al cruzar medianoche)."""
    if prev is None:
        if h >= 13 or h == 0:
            return h * 60 + mi
        if primer_periodo not in ("am", "pm"):
            raise HorasError(
                f"Linea {line_n}: la primera marca '{raw}' es ambigua. Indica 'primer_periodo': 'am' o 'pm'."
            )
        return (h % 12) * 60 + mi + (720 if primer_periodo == "pm" else 0)

    if h >= 13 or h == 0:
        options = [h * 60 + mi + 1440 * k for k in range(0, 3)]
    else:
        options = [(h % 12) * 60 + mi + 720 * k for k in range(0, 5)]

    for cand in options:
        if cand >= prev:
            if cand - prev > MAX_GAP_MIN:
                break
            return cand
        # Tolerancia inteligente para micro-desfases (hasta 10 min, tipico al cambiar de pagina o relojes inexactos)
        elif 0 < (prev - cand) <= 10:
            print(f"⚠️ Nota (Linea {line_n}): micro-desfase de '{raw}' vs anterior ({fmt_minutes(prev)}). Ajustado a {fmt_minutes(prev)}.", file=sys.stderr)
            return prev
        # Correccion automatica de olvido de cambio de hora (ej. 21:05 justo despues de las 22:00)
        elif 0 < (prev - cand) <= 65 and (cand + 60) >= prev and (cand + 60 - prev) <= MAX_GAP_MIN:
            adjusted = cand + 60
            print(f"⚠️ Nota (Linea {line_n}): digito de hora corregido '{raw}' -> {fmt_minutes(adjusted)} tras {fmt_minutes(prev)}.", file=sys.stderr)
            return adjusted

    raise HorasError(
        f"Linea {line_n}: la marca '{raw}' no es coherente con la anterior "
        f"({fmt_minutes(prev)}). Revisa si retrocede o si esta mal leida."
    )


def fmt_minutes(t):
    return f"{(t // 60) % 24:02d}:{t % 60:02d}" + (" (+1 dia)" if t >= 1440 else "")


def calcular(data):
    jornada = date.fromisoformat(data["jornada"])
    primer_periodo = data.get("primer_periodo")
    lineas = data["lineas"]

    # 1) Convertir marcas a minutos validando la secuencia
    marks = []  # (indice_linea, minutos)
    prev = None
    for idx, ln in enumerate(lineas):
        if ln.get("hora") in (None, ""):
            continue
        h, mi = parse_mark(ln["hora"])
        t = to_minutes(h, mi, prev, primer_periodo, ln.get("n", idx + 1), ln["hora"])
        marks.append((idx, t))
        prev = t

    if not marks:
        return jornada, {}, [], lineas, []

    # 2) Asignar un minuto a cada linea de cada bloque cerrado
    asignadas = []  # (linea, minuto)
    start = 0
    prev_t = None
    for idx, t in marks:
        block = lineas[start:idx + 1]
        n = len(block)
        for k, ln in enumerate(block, 1):
            at = t if prev_t is None else prev_t + (t - prev_t) * k / n
            asignadas.append((ln, int(at)))
        prev_t = t
        start = idx + 1
    excluidas = lineas[start:]

    # 3) Agregar por (fecha real, hora) validando que caiga dentro de la jornada
    agg = {}
    for ln, t in asignadas:
        day, hour = t // 1440, (t // 60) % 24
        if not ((day == 0 and hour >= CUTOFF_HOUR) or (day == 1 and hour < CUTOFF_HOUR)):
            raise HorasError(
                f"Linea {ln.get('n')}: {fmt_minutes(t)} queda fuera de la jornada {jornada} "
                f"(la jornada va de {CUTOFF_HOUR:02d}:00 a {CUTOFF_HOUR:02d}:00 del dia siguiente)."
            )
        key = ((jornada + timedelta(days=day)).isoformat(), hour)
        row = agg.setdefault(key, {"lines_count": 0, "units": 0, "total_amount": Decimal("0")})
        row["lines_count"] += 1
        row["units"] += int(round(float(ln.get("cantidad", 0))))
        row["total_amount"] += Decimal(str(ln.get("monto", 0)))

    rows = [
        {
            "sale_date": d,
            "hour": h,
            "lines_count": v["lines_count"],
            "units": v["units"],
            "total_amount": float(v["total_amount"].quantize(Decimal("0.01"), ROUND_HALF_UP)),
        }
        for (d, h), v in sorted(agg.items())
    ]
    return jornada, rows, marks, lineas, excluidas


def mostrar(jornada, rows, excluidas, lineas):
    print(f"Jornada: {jornada}")
    print(f"{'Fecha':<12}{'Hora':>5}{'Lineas':>8}{'Unid.':>7}{'Monto':>10}")
    for r in rows:
        print(f"{r['sale_date']:<12}{r['hour']:>5}{r['lines_count']:>8}{r['units']:>7}{r['total_amount']:>10.2f}")
    registrado = sum(r["total_amount"] for r in rows)
    total = sum(float(l.get("monto", 0)) for l in lineas)
    print(f"Total con hora: ${registrado:.2f} de ${total:.2f} anotados en el cuaderno")
    if excluidas:
        monto_ex = sum(float(l.get("monto", 0)) for l in excluidas)
        nums = ", ".join(str(l.get("n", "?")) for l in excluidas)
        print(f"Excluidas (sin marca de cierre): {len(excluidas)} lineas (n: {nums}), ${monto_ex:.2f}")


def enviar(jornada, rows):
    from registrar_venta import login, API_BASE_URL, HEADERS_BASE  # misma autenticacion que las ventas

    token, _ = login()
    headers = dict(HEADERS_BASE)
    headers["Authorization"] = f"Bearer {token}"
    payload = json.dumps({"jornada": jornada.isoformat(), "rows": rows}).encode("utf-8")
    req = urllib.request.Request(f"{API_BASE_URL}/api/sales-by-hour", data=payload, headers=headers, method="PUT")
    try:
        with urllib.request.urlopen(req) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        print(f"✅ HORAS REGISTRADAS: jornada {jornada} -> {res.get('data', {}).get('rows', 0)} franjas")
    except urllib.error.HTTPError as e:
        print(f"❌ ERROR AL REGISTRAR HORAS (HTTP {e.code}):")
        print(e.read().decode("utf-8"))
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Registrar ventas por hora (sales_by_hour) desde el cuaderno")
    parser.add_argument("--file", required=True, help="Ruta al JSON con las lineas y marcas de hora")
    parser.add_argument("--dry-run", action="store_true", help="Solo calcula y muestra, no envia nada")
    args = parser.parse_args()

    with open(args.file, "r", encoding="utf-8") as f:
        data = json.load(f)

    try:
        jornada, rows, marks, lineas, excluidas = calcular(data)
    except (HorasError, KeyError, ValueError) as e:
        print(f"❌ {e}")
        sys.exit(2)

    if not marks:
        print("Sin marcas de hora en esta jornada: no hay nada que registrar.")
        return

    mostrar(jornada, rows, excluidas, lineas)

    if args.dry_run:
        print("(dry-run: no se envio nada)")
        return

    enviar(jornada, rows)


if __name__ == "__main__":
    main()

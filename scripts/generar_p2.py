import json
from scripts.procesar_cuaderno import load_catalog_and_aliases, find_product, SALDO_A_FAVOR_ID

catalog_by_id, catalog_by_name, alias_map = load_catalog_and_aliases()

with open('tmp/raw_2026-11-11_p2.json') as f:
    raw_p2 = json.load(f)

processed_lines = []
for item in raw_p2:
    n = item.get('n')
    cant = item.get('cant', 1)
    texto = item.get('texto', '').strip()
    p_unit = item.get('precio')
    hora = item.get('hora')
    nota = item.get('nota')
    pid_override = item.get('producto_id')

    if pid_override and pid_override in catalog_by_id:
        prod = catalog_by_id[pid_override]
        match_type = 'ID directo'
    else:
        prod, match_type = find_product(texto, p_unit, catalog_by_id, catalog_by_name, alias_map)

    if not prod:
        print(f'Missing: {n} {texto}')
        continue

    if p_unit is None or p_unit <= 0:
        p_unit = float(prod.get('price_public', 0.0))

    subtotal = round(cant * p_unit, 2)
    if prod['id'] == SALDO_A_FAVOR_ID:
        cost_unit = 0.0
        cost_prov = 0.0
        benefit = subtotal
    else:
        cost_unit = float(prod.get('price_provider', 0.0))
        cost_prov = round(cant * cost_unit, 2)
        benefit = round(subtotal - cost_prov, 2)

    processed_lines.append({
        'n': n,
        'anotacion': f"{cant} {texto}" if not texto.startswith(str(cant)) else texto,
        'raw_text': texto,
        'product_id': prod['id'],
        'product_name': prod['name'],
        'cant': cant,
        'unit_price': p_unit,
        'subtotal': subtotal,
        'cost_unit': cost_unit,
        'cost_prov': cost_prov,
        'benefit': benefit,
        'hora': hora,
        'nota': nota or '',
        'match_type': match_type
    })

# Consolidate items
consolidated = {}
for line in processed_lines:
    pid = line['product_id']
    u_price = line['unit_price']
    key = (pid, u_price) if pid != SALDO_A_FAVOR_ID else (pid, 'saldo')

    if key not in consolidated:
        consolidated[key] = {
            'product_id': pid,
            'product_name': line['product_name'],
            'cant': 0,
            'unit_price': u_price,
            'subtotal': 0.0,
            'cost_prov': 0.0,
            'benefit': 0.0,
            'anotaciones': [],
            'notas': set()
        }

    c = consolidated[key]
    c['cant'] += line['cant']
    c['subtotal'] = round(c['subtotal'] + line['subtotal'], 2)
    c['cost_prov'] = round(c['cost_prov'] + line['cost_prov'], 2)
    c['benefit'] = round(c['benefit'] + line['benefit'], 2)
    c['anotaciones'].append(line['anotacion'])
    if line['nota']:
        c['notas'].add(line['nota'])

# Format for registrar_venta.py
final_items = []
table_rows = []
for idx, c in enumerate(consolidated.values(), 1):
    if c['product_id'] == SALDO_A_FAVOR_ID:
        q = 1
        u_p = c['subtotal']
        c_prov = 0.0
        ben = c['subtotal']
    else:
        q = c['cant']
        u_p = c['unit_price']
        c_prov = c['cost_prov']
        ben = c['benefit']

    final_items.append({
        'id': c['product_id'],
        'name': c['product_name'],
        'quantity': q,
        'unit_price': f"{u_p:.2f}",
        'total_price': f"{c['subtotal']:.2f}",
        'provider_price': f"{(c_prov / q):.2f}" if q > 0 else '0.00',
        'benefit': f"{ben:.2f}"
    })
    anot_str = " + ".join(c['anotaciones'][:4])
    if len(c['anotaciones']) > 4:
        anot_str += f" (+{len(c['anotaciones']) - 4} más)"
    nota_str = f" *({'; '.join(sorted(c['notas']))})*" if c['notas'] else ""
    table_rows.append(
        f"| {idx} | `{anot_str}` | `{c['product_name']}` | {q} | ${u_p:.2f} | ${c['subtotal']:.2f} | ${c_prov:.2f} | ${ben:.2f} | ✅ Seguro{nota_str} |"
    )

with open('tmp/venta_2026-11-11_p2.json', 'w', encoding='utf-8') as f:
    json.dump(final_items, f, indent=2, ensure_ascii=False)

tot = sum(float(x['total_price']) for x in final_items)
cost = sum(float(x['quantity']) * float(x['provider_price']) for x in final_items)
ben = sum(float(x['benefit']) for x in final_items)
print(f'venta_2026-11-11_p2.json saved with {len(final_items)} products. Total: ${tot:.2f}, Cost: ${cost:.2f}, Benefit: ${ben:.2f}')

with open('tmp/table_p2.md', 'w', encoding='utf-8') as f:
    f.write("\n".join(table_rows))

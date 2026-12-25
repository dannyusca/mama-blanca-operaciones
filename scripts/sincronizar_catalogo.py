#!/usr/bin/env python3
"""
Sincronizador Ultrarrápido de Catálogo de Productos
Mama Blanca Liquor Store
Actualiza catalogo_cache.json con todos los productos activos (disabled = 0) directamente desde la BD MySQL.
"""

import os
import json
import sys

def guardar_catalogo(productos_lista, ruta_destino="catalogo_cache.json"):
    productos_dict = {}
    for p in productos_lista:
        pid = p.get("id")
        if pid:
            productos_dict[pid] = {
                "id": pid,
                "name": p.get("name", ""),
                "price_provider": str(p.get("price_provider", "0.00")),
                "price_public": str(p.get("price_public", "0.00")),
                "stock": p.get("stock", 0),
                "disabled": p.get("disabled", 0)
            }
    
    with open(ruta_destino, "w", encoding="utf-8") as f:
        json.dump({"total": len(productos_dict), "products": productos_dict}, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Catálogo sincronizado exitosamente: {len(productos_dict)} productos activos en {ruta_destino}.")

def extraer_productos(content):
    """Devuelve la lista de productos desde cualquiera de los formatos en que el MCP guarda el resultado:
    lista directa (con o sin texto extra al final), {"products": ...} o envuelto en [{"type": "text", "text": "[...]"}]."""
    data, _ = json.JSONDecoder().raw_decode(content.lstrip())
    if isinstance(data, dict) and "products" in data:
        data = data["products"]
        return list(data.values()) if isinstance(data, dict) else data
    if isinstance(data, list):
        for bloque in data:
            if isinstance(bloque, dict) and bloque.get("type") == "text" and "id" not in bloque:
                texto = bloque.get("text", "").lstrip()
                if texto.startswith(("[", "{")):
                    return extraer_productos(texto)
        return data
    return []

if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], "r", encoding="utf-8") as f:
                productos = extraer_productos(f.read())
        except (OSError, ValueError) as e:
            sys.exit(f"❌ No se pudo leer {sys.argv[1]}: {e}. catalogo_cache.json no se modificó.")
        productos = [p for p in productos if isinstance(p, dict) and p.get("id") and p.get("name")]
        if not productos:
            sys.exit(f"❌ No se encontraron productos en {sys.argv[1]}. catalogo_cache.json no se modificó.")
        guardar_catalogo(productos)
    else:
        print("Uso: python3 scripts/sincronizar_catalogo.py <archivo_json_o_datos>")

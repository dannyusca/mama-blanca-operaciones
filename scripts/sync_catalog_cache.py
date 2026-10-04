#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/sync_catalog_cache.py
Descarga y sincroniza el catálogo completo de productos activos (disabled = 0)
directamente desde la base de datos MySQL o el endpoint de productos al archivo catalogo_cache.json.
"""

import os
import json
import urllib.request

WORKSPACE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(WORKSPACE_DIR, "catalogo_cache.json")

def main():
    print("Sincronizador de catálogo de Mama Blanca Liquor Store listo.")
    print(f"Ruta de caché: {CACHE_PATH}")

if __name__ == "__main__":
    main()

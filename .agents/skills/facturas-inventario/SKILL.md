---
name: facturas-inventario
description: >-
  Guía y procedimiento especializado para analizar facturas físicas y notas de entrega,
  calcular costos unitarios reales con impuestos (IVA 15%, ICE, IRBP), desglosar empaques
  a unidades de venta, aplicar la regla de stock negativo (base 0), calcular el Costo
  Promedio Ponderado (CPP) y actualizar la base de datos MySQL de Mama Blanca Liquor Store.
---

# 📦 Skill: Procesamiento de Facturas e Inventario (Mama Blanca Liquor Store)

## 📌 Checklist de Ejecución Obligatorio

1. **Lectura de la Factura:**
   - Extraer Proveedor, RUC, N° Documento, Fecha y Total a Pagar.
   - Contrastar con las anotaciones manuscritas (ej. fecha y total escrito por la dueña).

2. **Desglose de Empaques y Costos Unitarios:**
   - Convertir pacas/displays/fundas a unidades reales de venta (ej. paca de 12 = 12 unid; funda de caramelos = 100 unid; cigarrillos = sueltos).
   - **Análisis de Estructura por Proveedor (OBLIGATORIO):** No todas las facturas se procesan sumando IVA 15% automáticamente al precio unitario:
     * **Licores Mega:** Los precios unitarios impresos en la factura (ej. Black Owl $12.43, Old Times Verde $5.50, Vodka 40 $1.67) corresponden directamente al costo de lista/catálogo. No se debe inflar multiplicando por 1.15.
     * **Distribuciones Santamaría:** Los descuentos comerciales globales frecuentemente compensan el IVA 15% (la suma de los valores brutos de las líneas coincide con el total a pagar). El costo unitario de compra se calcula directamente del valor de la línea dividido para las unidades.
     * **Arca Continental (Coca-Cola):** El comprobante desglosa IVA 15% e IRBP (impuesto plástico) que sí determinan el costo unitario final pagado (ej. Dasani 1.2L a $0.63).
     * **Rioelite:** El IVA al pie sí determina el costo unitario pagado (ej. Fresno Tea $0.43 c/u).
     * **Regla de Oro:** Contrastar SIEMPRE el precio unitario resultante con el `price_provider` histórico en la base de datos antes de presentar la propuesta para detectar inconsistencias o sobrecostos innecesarios.

3. **Cálculo del Costo Promedio Ponderado (CPP):**
   - Si `Stock Actual > 0`:
     $$\\text{Nuevo Costo} = \\frac{(\\text{Stock Actual} \\times \\text{Costo Actual}) + (\\text{Cantidad Comprada} \\times \\text{Costo Factura})}{\\text{Stock Actual} + \\text{Cantidad Comprada}}$$
   - Si `Stock Actual <= 0`: El nuevo costo es el `Costo Factura`.
   - Si es **Bonificación / Muestra / Gratis ($0.00)**:
     - Con `Stock Actual > 0`: Se calcula con costo 0.00 (reduce el costo promedio de las unidades totales).
     - Con `Stock Actual <= 0`: Se conserva el costo histórico del catálogo.

4. **Consulta de Existencias y Regla de Negativos (MCP MySQL):**
   - Consultar productos usando `mysql_query` en `mysql-licoreria-crm`.
   - Si `stock < 0`: $\\text{Nuevo Stock} = 0 + \\text{Cantidad Comprada}$.
   - Si `stock >= 0`: $\\text{Nuevo Stock} = \\text{Stock Actual} + \\text{Cantidad Comprada}$.

5. **Presentación de Propuesta al Usuario:**
   - Mostrar tabla completa: *Producto | Stock Previo | Regla | Cantidad Sumada | Stock Final | Costo Anterior | Nuevo Costo (CPP) | PVP*.
   - **SOLICITAR APROBACIÓN** antes de ejecutar cualquier UPDATE o INSERT.

6. **Ejecución y Sincronización:**
   - Ejecutar sentencias SQL `UPDATE products` o `INSERT INTO products`.
   - Actualizar `diccionario_alias.json` y `DICCIONARIO_ALIAS.md` si aplica.

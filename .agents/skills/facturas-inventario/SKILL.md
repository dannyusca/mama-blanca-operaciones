---
name: facturas-inventario
description: >-
  Guía y procedimiento especializado para analizar facturas físicas y notas de entrega,
  calcular costos unitarios reales con impuestos (IVA 15%, ICE, IRBP), desglosar empaques
  a unidades de venta, aplicar la regla de stock negativo (base 0), calcular el Costo
  Promedio Ponderado (CPP) y actualizar la base de datos MySQL de Mama Blanca Liquor Store.
---

# 📦 Skill: Procesamiento de Facturas e Inventario (Mama Blanca Liquor Store)

## 🗄️ Conexión

Servidor MCP `mysql-licoreria-crm`, herramienta `mysql_query` (parámetro `sql`). Tabla `products`: `id`, `account_id` (`0a2c8abb-8282-4bdd-900b-55bdcc50a711`), `name`, `stock`, `price_provider`, `price_public`, `disabled`. Es la base **de producción**: ningún `UPDATE` ni `INSERT` sin aprobación del usuario.

## 📌 Checklist de Ejecución Obligatorio

1. **Lectura de la Factura:**
   - Extraer Proveedor, RUC, N° Documento, Fecha y Total a Pagar.
   - Contrastar con las anotaciones manuscritas (ej. fecha y total escrito por la dueña).

2. **Desglose de Empaques y Costos Unitarios:**
   - Convertir pacas/displays/fundas a unidades reales de venta (ej. paca de 12 = 12 unid; funda de caramelos = 100 unid; cigarrillos = sueltos).
     * **Tiras de cigarrillos (regla confirmada):** Elefante = **200 cigarrillos/tira** (10 cajas × 20); Carnival = **200 cigarrillos/tira** (10 cajas × 20); **Marlboro Doble Cápsula = 100 cigarrillos/tira** (10 cajas × 10).
   - **Análisis de Estructura por Proveedor (OBLIGATORIO):** No todas las facturas se procesan sumando IVA 15% automáticamente al precio unitario:
     * **Licores Mega:** Los precios unitarios impresos en la factura (ej. Black Owl $12.43, Old Times Verde $5.50, Vodka 40 $1.67) corresponden directamente al costo de lista/catálogo. No se debe inflar multiplicando por 1.15.
     * **Distribuciones Santamaría:** Los descuentos comerciales globales frecuentemente compensan el IVA 15% (la suma de los valores brutos de las líneas coincide con el total a pagar). El costo unitario de compra se calcula directamente del valor de la línea dividido para las unidades.
     * **Arca Continental (Coca-Cola) y The Tesalia Springs Company:** El comprobante desglosa ICE (si aplica), IVA 15% (sobre base + ICE) e IRBP (`$0.02`/botella PET) que sí determinan el costo unitario final pagado. En packs mixtos promocionales de tamaños distintos (ej. `6x1L + 6x350ml`), descontar primero el IRBP (`$0.02`/botella) y repartir el remanente proporcionalmente al volumen (litros) + `$0.02` de IRBP por unidad.
     * **Azende Logistics:** Restar el descuento por línea del bruto y sumar IVA 15% al valor neto resultante.
     * **Dinadec S.A.:** Precios por `CA` (canastilla/termo) están sin IVA; aplicar `× 1.15` y dividir para las unidades del empaque (6 o 12). Diferenciar `LATA` de `NRB` (botella no retornable). En facturas `PRODUCTO GRATIS` (por puntos), validar físicamente los sabores entregados.
     * **Rioelite / Rioelite2:** El IVA al pie sí determina el costo unitario pagado (ej. Fresno Tea $0.43 c/u; Chupete Plop 432g / 24 unid = $0.09 c/u; Tumix `*100`; Jaazz `*120`).
     * **Dicosavi:** En confitería y galletas, comparar siempre los precios unitarios con los valores históricos del catálogo antes de sumar IVA.
     * **Regla de Oro:** Contrastar SIEMPRE el precio unitario resultante con el `price_provider` histórico en la base de datos antes de presentar la propuesta para detectar inconsistencias, sobrecostos o márgenes comprimidos frente al PVP (avisar si conviene ajustar el PVP).

3. **Cálculo del Costo Promedio Ponderado (CPP):**
   - Si `Stock Actual > 0`:
     $$\\text{Nuevo Costo} = \\frac{(\\text{Stock Actual} \\times \\text{Costo Actual}) + (\\text{Cantidad Comprada} \\times \\text{Costo Factura})}{\\text{Stock Actual} + \\text{Cantidad Comprada}}$$
   - Si `Stock Actual <= 0`: El nuevo costo es el `Costo Factura`.
   - Si es **Bonificación / Muestra / Gratis ($0.00)**:
     - Con `Stock Actual > 0`: Se aplica CPP con costo `0.00` (reduce el costo promedio de las unidades totales).
     - Con `Stock Actual <= 0` o **Producto Nuevo**: Se asigna **`$0.01`** como `price_provider` (NUNCA conservar ni inventar el costo referencial de catálogo/factura), para que al venderlo el sistema registre casi el 100% de ganancia real (`PVP - $0.01`). En futuras compras pagadas se promediará vía CPP.

4. **Consulta de Existencias, Combos y Regla de Negativos (MCP MySQL):**
   - Consultar productos usando `mysql_query` en `mysql-licoreria-crm`.
   - Si `stock < 0`: $\\text{Nuevo Stock} = 0 + \\text{Cantidad Comprada}$.
   - Si `stock >= 0`: $\\text{Nuevo Stock} = \\text{Stock Actual} + \\text{Cantidad Comprada}$.
   - **Combos / Sixpacks (`is_bundled_product = 1`):** Al vender un sixpack/combo el ERP descuenta stock tanto del padre como del producto individual hijo en `bundled_product_details`. Si ingresa un sixpack, verificar que `bundled_product_details` apunte al producto hijo correcto y confirmar si se actualiza el stock del padre además del individual.

5. **Presentación de Propuesta al Usuario:**
   - Mostrar tabla completa: *Producto | Stock Previo | Regla | Cantidad Sumada | Stock Final | Costo Anterior | Nuevo Costo (CPP) | PVP*.
   - Si hay notas manuscritas genéricas (ej. `"15 Papa"`) o productos nuevos, pedir distribución exacta / PVP antes de ejecutar.
   - **SOLICITAR APROBACIÓN** antes de ejecutar cualquier UPDATE o INSERT.

6. **Ejecución y Sincronización:**
   - Ejecutar sentencias SQL `UPDATE products` o `INSERT INTO products`. Cuando `stock >= 0`, usar siempre suma relativa (`stock = stock + <cantidad>`) para no pisar ventas concurrentes registradas mientras se analizaba la factura; validar después con `SELECT`.
   - Actualizar `catalogo_cache.json`, `diccionario_alias.json` y `DICCIONARIO_ALIAS.md` si aplica.

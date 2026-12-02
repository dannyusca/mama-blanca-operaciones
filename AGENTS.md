# 🏢 Reglas y Guía Operativa del Asistente - Mama Blanca Liquor Store

Este documento rige el comportamiento del asistente en este espacio de trabajo para cualquier conversación nueva o existente.

---

## 🎯 Objetivos Principales
1. **Facturas Físicas y Notas de Entrega (Compras/Proveedores):** Analizar facturas, calcular costos reales con impuestos, aplicar la regla de stock negativo (base 0), calcular el **Costo Promedio Ponderado (CPP)**, actualizar el stock y costo en MySQL y registrar productos nuevos.
2. **Notas de Ventas Diarias Manuscritas (Cuaderno):** Analizar fotos del cuaderno de ventas, transcribir, consolidar ítems repetidos, mapear a productos en BD, presentar la tabla de verificación estándar y registrar la venta en el CRM vía API tras confirmación.
3. **Contenido Diario para Redes Sociales (TikTok, Facebook, Instagram):** Cuando pidan "qué publico hoy" o el contenido de un día específico, seguir `.agents/skills/contenido-diario-rrss/SKILL.md` — consulta `rrss/CALENDARIO_CONTENIDO_SEMANAL.md` y `rrss/TRIAGE_CONTENIDO_TIKTOK.md` (documentos de referencia fija en este proyecto), verifica visualmente cualquier video antes de recomendarlo (regla de oro: nunca confiar en el nombre del archivo), y entrega pieza/concepto + canción (si aplica) + hashtags + caption por plataforma. El contenido generado día a día y el registro de lo publicado viven en `Mamá Blanca Liquor Store - iCloud/Contenido con IA por dias completos/`.

---

## 🗄️ Conexión y Credenciales del CRM

* **Base de Datos MySQL (Lectura y Actualización de Compras):**
  * Servidor MCP: `mysql-licoreria-crm` -> Herramienta: `mysql_query` (Parámetro: `sql`).
  * Tabla `products`: `id`, `account_id` (`0a2c8abb-8282-4bdd-900b-55bdcc50a711`), `name`, `stock`, `price_provider`, `price_public`, `disabled`.
* **API del CRM (Escritura / Ventas):**
  * URL Base: `https://api-licoreria.lce-tech.com`
  * Login: `POST /api/auth` con `email: "wolfpkmur@gmail.com"`, `password: "Admin1234@"`
  * Crear Venta: `POST /api/sales`
  * Obtener Consecutivo: `GET /api/sales/count`
  * `status_id`: `24c3334e-7cef-11ef-8358-0242ac140002` (FACTURADO)
  * `client_id`: `Consumidor final`
  * `user_id`: `Agregarlo en el Backend`

---

## 📌 Reglas de Negocio Obligatorias

### 1. 🛑 Regla de Stocks Negativos (Facturas de Compra)
* Si `stock < 0` en BD: $\\text{Nuevo Stock} = 0 + \\text{Cantidad Comprada}$
* Si `stock \\ge 0$: $\\text{Nuevo Stock} = \\text{Stock Actual} + \\text{Cantidad Comprada}$

### 2. 📊 Regla del Costo Promedio Ponderado (CPP)
Para mantener la valoración contable y márgenes precisos:
* **Fórmula General:**
  $$\\text{Nuevo Costo Proveedor} = \\frac{(\\text{Stock Previo} \\times \\text{Costo Previo}) + (\\text{Cantidad Comprada} \\times \\text{Costo Factura})}{\\text{Stock Previo} + \\text{Cantidad Comprada}}$$
* **Casos Especiales:**
  * **Si `Stock Previo <= 0`:** El nuevo costo pasa a ser directamente el `Costo Factura`.
  * **Mercadería Gratis / Bonificaciones / Puntos (Costo Factura = $0.00):**
    * Si `Stock Previo > 0`: Se aplica la fórmula con `Costo Factura = 0.00`, lo que reduce el costo promedio de las unidades totales (mayor margen).
    * Si `Stock Previo <= 0` o es **Producto Nuevo**: Se asigna **`$0.01`** como `price_provider` (NUNCA el costo referencial de catálogo), para que el sistema no quede en `$0.00` y al venderse refleje casi el 100% de ganancia real (`PVP - $0.01`). Cuando luego se compre con factura pagada, se actualizará vía CPP.
* **Estructura de Costo según Proveedor:**
  * **Licores Mega:** Los precios unitarios de la factura representan el costo directo pactado del catálogo; no inflar con IVA.
  * **Distribuciones Santamaría:** Los descuentos globales compensan el IVA (total a pagar = suma bruta de líneas); el costo unitario se divide directamente del valor neto de línea.
  * **Arca Continental (Coca-Cola) y The Tesalia Springs Company:** Desglosan ICE (si aplica), IVA 15% (sobre base + ICE) e IRBP (`$0.02`/botella PET) que sí determinan el costo unitario real pagado.
  * **Azende Logistics:** Cada línea muestra bruto y descuento; la base imponible es `(bruto - descuento)` y se suma IVA 15%.
  * **Dinadec S.A.:** Los precios por caja/canastilla/termo (`CA`) están sin IVA; sumar IVA 15% y dividir para las unidades reales (6, 12, etc.). Diferenciar `LATA` de `NRB` (botella no retornable). En facturas `PRODUCTO GRATIS` ("Por puntos"), confirmar con el usuario si llegaron todos los sabores de la factura o hubo reemplazos físicos.
  * **Rioelite / Rioelite2:** El IVA 15% al pie sí determina el costo unitario real pagado.
  * **Regla de Consistencia:** Comparar siempre el costo factura con el `price_provider` histórico en BD antes de presentar la tabla de verificación.

### 3. 📝 Protocolo de Ventas Diarias Manuscritas
Cuando el usuario envíe fotos de ventas del cuaderno:
1. **Paso 0 - Sincronización Fresca de BD (OBLIGATORIO):** Antes de mapear cualquier venta, consultar a MySQL la lista de productos activos (`SELECT id, name, price_provider, price_public, stock, disabled FROM products WHERE disabled = 0;`) y actualizar `catalogo_cache.json`. Esto garantiza que productos recién creados en el sistema siempre estén disponibles de inmediato sin desactualizaciones.
2. **Transcribir y Consolidar:** Agrupar productos idénticos vendidos en el día (ej. 8 Lark sueltos, 3 medias de Lark, etc.).
3. **Matching y Consolidación Instantánea con `scripts/procesar_cuaderno.py`:** Transcribir las líneas a `tmp/raw_YYYY-MM-DD.json` y ejecutar `python3 scripts/procesar_cuaderno.py --fecha YYYY-MM-DD --input tmp/raw_YYYY-MM-DD.json`. Este motor unificado resuelve IDs, consolida ítems, genera automáticamente `tmp/venta_YYYY-MM-DD.json` y `tmp/horas_YYYY-MM-DD.json`, ejecuta el `--dry-run` e imprime la tabla de verificación en < 1 segundo, eliminando scripts descartables y errores manuales.
4. **Formato de Tabla OBLIGATORIO (Control de Seguridad):**
   Presentar SIEMPRE la tabla de verificación consolidada al usuario:
   `# | Anotación en Cuaderno ✍️ | Producto Identificado en Sistema 🏷️ | Cant. | P. Venta Unit. | Subtotal | Costo Prov. | Tu Ganancia | Estado`
5. **Pedir Confirmación:** **NUNCA** llamar a la API sin confirmación previa del usuario.
6. **Ejecución Instantánea:** Tras el visto bueno del usuario, ejecutar el motor maestro:
   `python3 scripts/registrar_venta.py --fecha YYYY-MM-DD --file tmp/venta_YYYY-MM-DD.json` con `BypassSandbox: true`, seguido de `python3 scripts/registrar_horas.py --file tmp/horas_YYYY-MM-DD.json`.
7. **Cero Errores 500/422:** Todos los números decimales (`unit_price`, `total_price`, `provider_price`, `benefit`) DEBEN ir formateados estrictamente a 2 decimales.
8. 💰 **Regla de Saldo a Favor (Ganancia Pura):** El producto `Saldo a favor` (`80f54333-f849-40e5-911d-c1253dd8d366`) SIEMPRE tiene costo de proveedor `0.00` (`price_provider = 0.00`). Todo monto registrado bajo saldo a favor es **100% ganancia neta pura** (`benefit = total_price`).
9. ⏱️ **Ventas por Hora (Anti-Demoras):** Si la foto trae marcas de hora en el margen, usar la **misma transcripción** (estrictamente en 1 solo pase, sin releer fotos ni recortar imágenes con `sips`) integrada en `scripts/procesar_cuaderno.py`. El script `registrar_horas.py` cuenta con **tolerancia inteligente** (auto-nivela micro-desfases de <= 10 min por cambio de página y corrige olvidos de cambio de hora). Mostrar el `--dry-run` junto a la tabla de verificación y, tras el visto bueno, ejecutar `python3 scripts/registrar_horas.py --file tmp/horas_YYYY-MM-DD.json`. Prohibido hacer `pip install` o pausas innecesarias.
10. ⚡ **Velocidad de Flujo Directo:** Transcripción ➔ `scripts/procesar_cuaderno.py` ➔ Presentación inmediata de tabla de verificación (< 1 min total). Tras confirmación ➔ API (< 10 seg).
11. ⚠️ **Transparencia en la Columna de ESTADO (Obligatorio):** Si ante cualquier producto, cantidad, precio manuscrito o emparejamiento existe la más mínima duda o falta de 100% de certeza, DEBES indicarlo explícitamente en la columna `Estado` (ej. `⚠️ Verificar: [motivo/duda]`) en lugar de poner ciegamente `✅ Seguro`. Nunca ocultar ni suponer una lectura dudosa.

### 4. 📚 Diccionarios, Caché y Auto-Aprendizaje
* Consultar y actualizar siempre:
  * `catalogo_cache.json` (Catálogo local sincronizado con todos los productos activos de BD).
  * `diccionario_alias.json` y `DICCIONARIO_ALIAS.md` (con nuevos términos manuscritos aprendidos).
  * `PRODUCTOS_POR_CREAR.md` (para productos no existentes formalmente en catálogo).

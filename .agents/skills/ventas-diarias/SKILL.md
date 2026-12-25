---
name: ventas-diarias
description: Guía y protocolo estandarizado para transcribir, consolidar, verificar y registrar las ventas diarias manuscritas del cuaderno en el CRM de Mama Blanca Liquor Store.
---

# 📖 Protocolo de Ventas Diarias Manuscritas - Mama Blanca Liquor Store

Este skill define el procedimiento exacto que cualquier agente debe seguir al procesar las fotos del cuaderno de ventas diarias.

---

## 🗄️ Conexión al CRM

* **MySQL (lectura):** servidor MCP `mysql-licoreria-crm`, herramienta `mysql_query` (parámetro `sql`). Tabla `products`: `id`, `account_id` (`0a2c8abb-8282-4bdd-900b-55bdcc50a711`), `name`, `stock`, `price_provider`, `price_public`, `disabled`.
* **API (escritura):** `https://api-licoreria.lce-tech.com` · `POST /api/auth` · `GET /api/sales/count` · `POST /api/sales`.
* **Credenciales:** en el archivo `.env` de la raíz (`CRM_EMAIL`, `CRM_PASSWORD`; plantilla en `.env.example`). Los scripts las leen solos: **no las copies en el chat ni en ningún documento.**
* `status_id`: `24c3334e-7cef-11ef-8358-0242ac140002` (FACTURADO) · `client_id`: `Consumidor final` · `user_id`: lo agrega el backend.

## 🔒 Reglas que no se saltan

* **NUNCA** escribir en el sistema sin confirmación previa del usuario.
* 💰 **Saldo a favor** (`80f54333-f849-40e5-911d-c1253dd8d366`): costo de proveedor siempre `0.00`; todo el monto es ganancia neta (`benefit = total_price`).
* **Decimales:** `unit_price`, `total_price`, `provider_price` y `benefit` van estrictamente a 2 decimales (evita errores 500/422).
* ⚠️ **Columna Estado:** ante la más mínima duda de producto, cantidad, precio o emparejamiento, escribir `⚠️ Verificar: [motivo]`. Nunca poner `✅ Seguro` a una lectura dudosa.

---

## 🎯 Flujo de Trabajo Obligatorio (Paso a Paso)

### 0. 🔄 Sincronización Fresca de BD (OBLIGATORIO)
* Al recibir nuevas fotos de ventas, realizar **SIEMPRE** una consulta inicial a MySQL para obtener todos los productos activos:
  `SELECT id, name, price_provider, price_public, stock, disabled FROM products WHERE disabled = 0;`
* Si el resultado excede el límite y el MCP lo guarda en un archivo `.txt`, sincronizar en 1 solo comando con:
  `python3 scripts/sincronizar_catalogo.py <ruta_al_output.txt>`
  *(El script acepta el `.txt` o `.json` del MCP tal cual, incluso envuelto en `[{"type": "text", ...}]` o con texto extra al final, y actualiza `catalogo_cache.json` al instante. Si no encuentra productos, se detiene con error y no toca el caché).*

### 1. 🔍 Lectura y Transcripción de Imágenes
* Transcribir minuciosamente cada línea escrita a mano en todas las fotos subidas (en **1 solo pase**).
* **Notas y marcas referenciales del cuaderno:**
  * Marcas `*` al lado del precio y notas al margen como `cafeteria $0.50 ddep.`, `transf`, `s/b`, `c/b` son **solo referenciales para quien atiende** y **entran como venta normal** sin marcarlas como `⚠️ Verificar` (salvo que realmente falte precio o exista duda sobre qué producto o cantidad se vendió).
  * **Precio escrito manda:** si el cuaderno trae un precio unitario distinto al de catálogo (ej. `cubata $2.70`, `pilsener c/b $3.00`, `cielo limonada $0.40`, `chupete plop $0.20`), **respetar siempre el precio del cuaderno** sin detener el flujo ni pedir confirmación extra por el precio; también usar el precio para desambiguar homónimos o contradicciones de tamaño (ej. `Detodito $1.00` = `Papas Mixtas (De Todito)` vs `$2.00` = `Detodito natural / picante`; `switch pequeño azul $3.00` = `Switch Normal AZUL Bongo Bongo`).
  * **Prioridad `MUNDIAL`:** en cervezas con versión `MUNDIAL` (ej. `Club lata 355ml`), priorizar el ítem `MUNDIAL` mientras tenga `stock > 0`.
* ⏱️ **Marcas de hora (opcional, mismo análisis de la foto):** el vendedor a veces anota la hora en el margen derecho. Cada marca **cierra el bloque** de líneas anteriores (el rango va desde la marca previa hasta ella). Al transcribir, guardar **en el orden del cuaderno** cada línea con su cantidad, su monto y su marca (o sin marca). `registrar_horas.py` acepta formato `24:xx` (madrugada) y si hay un error obvio de copiado de monto en la columna hora (ej. `$23.20` -> `23:20` entre `20:58` y `21:28`), dejar esa línea con `hora: null` para que se asigne al bloque correspondiente. **No volver a analizar la foto** para esto: se reutiliza la misma transcripción. Detalle en el Paso 6.

### 2. 🗄️ Mapeo y Consolidación Instantánea con `scripts/procesar_cuaderno.py`
* Si se necesita buscar rápido un producto o stock en el caché local sin scripts ad-hoc, usar:
  `python3 scripts/procesar_cuaderno.py --buscar "texto"`
* Guardar las líneas transcritas en `tmp/raw_YYYY-MM-DD.json` (si vienen varios días en un lote, generar todos los `raw` y procesarlos en un solo comando encadenado) y ejecutar:
  ```bash
  python3 scripts/procesar_cuaderno.py --fecha YYYY-MM-DD --input tmp/raw_YYYY-MM-DD.json
  ```
* **Este script maestro unificado realiza automáticamente en < 1 segundo:**
  * Matching con `catalogo_cache.json` y `diccionario_alias.json`.
  * Desambiguación por precio unitario para homónimos (ej. Coca-Cola 1L vs 3L).
  * Consolidación de ítems repetidos.
  * Regla de Saldo a favor (100% beneficio, costo $0.00).
  * Generación directa de `tmp/venta_YYYY-MM-DD.json` (esquema validado para `registrar_venta.py`).
  * Generación directa de `tmp/horas_YYYY-MM-DD.json` (esquema validado para `registrar_horas.py`).
  * Ejecución automática de `scripts/registrar_horas.py --dry-run`.
  * Renderizado inmediato de la tabla de verificación estándar en Markdown.

### 3. 📊 Presentación de la Tabla de Validación (OBLIGATORIO)
**NUNCA** ejecutar la llamada a la API sin antes mostrar la tabla consolidada y pedir confirmación al usuario.

La tabla DEBE seguir este formato exacto:

| # | Anotación en Cuaderno ✍️ | Producto Identificado en Sistema 🏷️ | Cant. | P. Venta Unit. | Subtotal | Costo Prov. | Tu Ganancia | Estado |
|---|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | `club grande con botella (3 botellas)` | `MUNDIAL - Cerveza Club con botella - 1L` | 3 | $3.00 | $9.00 | $1.75 | $3.75 | ✅ Seguro |
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

* Incluir notas al pie para cualquier producto ambiguo, nuevo, o saldo a favor especial.
* Mostrar el **Total Venta Bruta** y la **Ganancia Neta Estimada**.
* ⏱️ **Si la foto trae marcas de hora**, mostrar debajo una segunda tabla pequeña con el resultado de `registrar_horas.py --dry-run` (Paso 6), para que se confirme todo junto en un solo visto bueno.

### 4. 🚀 Ejecución Instantánea en CRM (Post-Confirmación)
Una vez que el usuario dé su visto bueno (`"procede"`, `"si"`, etc.), ejecutar el motor maestro reutilizable con `BypassSandbox: true` (requiere red hacia `api-licoreria.lce-tech.com`). Si son varios días en un lote, encadenar venta y horas de todos los días confirmados en un solo flujo:
```bash
python3 scripts/registrar_venta.py --fecha YYYY-MM-DD --file tmp/venta_YYYY-MM-DD.json
```
*(o pasando `--json '[...]'`).*

* **El script maestro gestiona automáticamente:**
  * Login a la API (`POST /api/auth`).
  * Obtención de consecutivo (`GET /api/sales/count`).
  * Formateo estricto de números decimales a 2 dígitos (`unit_price`, `total_price`, `provider_price`, `benefit`).
  * Envío de venta (`POST /api/sales`) en < 1 segundo con headers WAF.
  * Notificación clara del número de venta (`MBLS-001-XXXX`) y ganancia neta.

### 5. 📚 Actualización de Conocimiento
* Registrar nuevos alias en `diccionario_alias.json` y `DICCIONARIO_ALIAS.md`.
* Si se identificó algún producto nuevo no catalogado, agregarlo a `PRODUCTOS_POR_CREAR.md`.

### 6. ⏱️ Ventas por Hora (OPCIONAL, independiente de la venta)
Solo si la foto trae marcas de hora. Alimenta la tabla `sales_by_hour` del CRM para ver a qué horas se vende más. **No toca ventas, stock ni el Paso 4**: si algo falla aquí, la venta ya registrada queda intacta (no reintentar la venta).

1. **Sin segunda lectura de la foto.** Con la transcripción ya hecha, escribir `tmp/horas_YYYY-MM-DD.json` (`YYYY-MM-DD` = día de la jornada, el día en que abrió el turno):
```json
{
  "jornada": "2026-10-01",
  "primer_periodo": "am",
  "lineas": [
    {"n": 1, "cantidad": 1, "monto": 0.30, "hora": "10:36"},
    {"n": 2, "cantidad": 2, "monto": 1.00}
  ]
}
```
   * `lineas`: **todas** las líneas del cuaderno, **en orden**, con `hora` tal como está escrita (`"10:36"`, `"12.00"`, `"1206"`, `"1:20"`) o sin ella. Aquí **no** se consolidan productos: cada línea queda como está en el cuaderno. `cantidad` y `monto` son los de la línea.
   * `primer_periodo` (`"am"`/`"pm"`): solo hace falta si la primera marca es ambigua (1 a 12). Si no se sabe, **preguntar al usuario**, no adivinar.
2. **Dry-run (antes de la confirmación)**:
   `python3 scripts/registrar_horas.py --file tmp/horas_YYYY-MM-DD.json --dry-run`
   Muestra hora, líneas, unidades y monto, y las líneas finales **excluidas** por no tener marca de cierre. Incluir esa tabla en la verificación del Paso 3.
3. **Tras el visto bueno** y **después** de `registrar_venta.py` (Paso 4):
   `python3 scripts/registrar_horas.py --file tmp/horas_YYYY-MM-DD.json` con `BypassSandbox: true`. Reenviar una jornada la **reemplaza completa** (no duplica).

**Reglas que aplica el script (con tolerancia inteligente):**
* Pasa a 24h por secuencia (cada marca avanza respecto a la anterior; "1:20" tras "12:40" es 13:20) y cruza medianoche: lo posterior cae en la fecha real del día siguiente, pero cuenta como la misma jornada.
* **Tolerancia de Micro-Desfases (<= 10 min):** Si al cambiar de página o por reloj inexacto hay un leve retroceso (ej. 19:35 a 19:33), el script lo nivela automáticamente a la hora previa sin detener el flujo.
* **Corrección de Olvido de Hora (desfase de 1h):** Si tras cambiar de hora se anota el minuto con la hora vieja (ej. 21:05 inmediatamente tras las 22:00), el script detecta y corrige el dígito a 22:05 automáticamente.
* Si hay un retroceso mayor o un salto sospechoso (> 4 h), se detiene con error para revisión.
* Las líneas sin marca se reparten de forma pareja dentro de su bloque. Las líneas finales sin marca de cierre **no se registran**.
* Si la foto no trae ninguna marca, **omitir este paso** sin avisar como error.
* `lines_count` son líneas del cuaderno, **no clientes**.

---

## ⚡ Reglas de Velocidad y Eficiencia Operativa (Anti-Demoras)
1. **Flujo de 1 Solo Pase:** Transcribir las fotos una única vez. NUNCA volver a recortar (`sips`, crops) ni re-examinar imágenes tras la lectura inicial.
2. **Cero Instalación de Paquetes:** Está terminantemente PROHIBIDO ejecutar `pip install` o intentar instalar dependencias en tiempo de ejecución. Todo se procesa con Python estándar y scripts nativos del repositorio.
3. **Generación Simultánea en Memoria:** Crear `tmp/items_YYYY-MM-DD.json` y `tmp/horas_YYYY-MM-DD.json` en un solo script rápido y pasar de inmediato a la tabla de verificación.
4. **Mapeo Instantáneo con Caché:** Usar `catalogo_cache.json` y `diccionario_alias.json` para mapeos directos en milisegundos.


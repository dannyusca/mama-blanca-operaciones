---
name: ventas-diarias
description: Guía y protocolo estandarizado para transcribir, consolidar, verificar y registrar las ventas diarias manuscritas del cuaderno en el CRM de Mama Blanca Liquor Store.
---

# 📖 Protocolo de Ventas Diarias Manuscritas - Mama Blanca Liquor Store

Este skill define el procedimiento exacto que cualquier agente debe seguir al procesar las fotos del cuaderno de ventas diarias.

---

## 🎯 Flujo de Trabajo Obligatorio (Paso a Paso)

### 0. 🔄 Sincronización Fresca de BD (OBLIGATORIO)
* Al recibir nuevas fotos de ventas, realizar **SIEMPRE** una consulta inicial a MySQL para obtener todos los productos activos:
  `SELECT id, name, price_provider, price_public, stock, disabled FROM products WHERE disabled = 0;`
* Actualizar de inmediato `catalogo_cache.json`. Esto toma apenas ~150ms y asegura que cualquier producto recién creado o actualizado en el CRM esté disponible al instante para el matching.

### 1. 🔍 Lectura y Transcripción de Imágenes
* Transcribir minuciosamente cada línea escrita a mano en todas las fotos subidas.
* Identificar precios individuales y notas al margen (ej. `s/b`, `c/b`, `Teto`, `Isabel`, `D. Favor`, `transf`, `tax`).
* ⏱️ **Marcas de hora (opcional, mismo análisis de la foto):** el vendedor a veces anota la hora en el margen derecho. Cada marca **cierra el bloque** de líneas anteriores (el rango va desde la marca previa hasta ella). Al transcribir, guardar **en el orden del cuaderno** cada línea con su cantidad, su monto y su marca (o sin marca). **No volver a analizar la foto** para esto: se reutiliza la misma transcripción. Detalle en el Paso 6.

### 2. 🗄️ Mapeo y Búsqueda Ultrarrápida (Catálogo Fresco en Memoria)
* Consultar el `catalogo_cache.json` recién sincronizado y `diccionario_alias.json` para hacer el matching en milisegundos sin peticiones SQL repetitivas uno por uno.
* **Reglas de Productos Comunes:**
  * **Cigarrillos sueltos:** Lark a $0.50, Elephant a $0.25/$0.30, Carnival Sandia/Doble a $0.25/$0.30, Marlboro Doble/Sandia a $0.50.
  * **Medias cajetillas (10u):** 1/2 Lark a $3.50, 1/2 Marlboro a $3.50, 1/2 Carnival a $1.50, 1/2 Elefante a $1.50.
  * **Cervezas 1L:** Verificar si es `sin botella` ($2.60 / $2.70) o `con botella` ($3.00). Usar los productos estándar activos en BD (`Cerveza Pilsener con/sin botella`, `MUNDIAL - Cerveza Club con/sin botella`).
  * **Saldo a favor (Ganancia Pura):** Producto ID `80f54333-f849-40e5-911d-c1253dd8d366` ($0.01 por unidad). Costo de proveedor SIEMPRE $0.00 (`price_provider = 0.00`), ganancia es 100% del valor cobrado (`benefit = total_price`). Usar `quantity = total_cents` (ej. $1.00 = 100 unidades).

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
Una vez que el usuario dé su visto bueno (`"procede"`, `"si"`, etc.), ejecutar el motor maestro reutilizable:
```bash
python3 scripts/registrar_venta.py --fecha YYYY-MM-DD --json '[...]'
```
*(o guardando los items en un archivo temporal y pasando `--file ...`).*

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


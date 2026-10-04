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

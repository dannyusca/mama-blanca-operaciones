# Mamá Blanca Liquor Store — Carpeta de arranque

Mapa para **cualquier agente de IA** (Claude Code, Codex, Antigravity/Gemini…). Aquí no están las reglas detalladas: identifica la tarea, ve a la fila y **lee esa skill o guía completa antes de actuar**. Responde en español.

## 1. Qué hacer según el pedido

| Pedido | Leer y seguir | Dónde se trabaja |
|---|---|---|
| Fotos del cuaderno de ventas | `.agents/skills/ventas-diarias/SKILL.md` | Aquí |
| Factura o nota de entrega de proveedor | `.agents/skills/facturas-inventario/SKILL.md` | Aquí |
| "Qué publico hoy / esta semana" | `.agents/skills/contenido-diario-rrss/SKILL.md` | Aquí e iCloud |
| Idea, boceto y copy para armar en Canva | `.agents/skills/publicidad-banners-productos/SKILL.md` | Aquí e iCloud |
| Post, story o reel **terminado** (PNG o MP4) | `AGENTS.md` y `skills/recepcion-de-pedido/SKILL.md` de HyperFrames | HyperFrames |
| Cambios al sistema (ERP, POS, API, app) | `AGENTS.md` del repositorio ERP | ERP |

Si el pedido de publicidad no deja claro si quiere **idea para Canva** o **pieza terminada**, pregúntalo.

## 2. Carpetas

| Nombre | Ruta | Contiene |
|---|---|---|
| Arranque (esta) | `~/Documents/Proyectos/Mama Blanca Liquor Store` | Ventas, facturas, catálogo, estrategia de redes |
| iCloud | `~/Library/Mobile Documents/com~apple~CloudDocs/Work/Mamá Blanca Liquor Store - iCloud` | Fotos, videos, contenido generado, registro de publicaciones |
| HyperFrames | `~/Documents/Repositories/PERSONAL/hyperframes-videos/clientes/mamablanca` | Piezas publicitarias renderizadas (`BRIEF.md`, `brand/`, `piezas/`) |
| ERP | `~/Documents/Repositories/MAMABLANCA/erp-liquor-store-mb` | Código del sistema en producción |

**Antes de trabajar en otra carpeta, lee su `AGENTS.md`:** sus reglas no se cargan solas desde aquí.

## 3. Reglas comunes (siempre)

1. **El CRM y su base de datos son de producción.** Ninguna escritura (venta, `UPDATE`, `INSERT`, API) sin mostrar la propuesta y recibir confirmación.
2. **Datos del negocio** (horario, dirección, contacto): solo desde [`NEGOCIO.md`](NEGOCIO.md).
3. **No inventes** datos. Si dudas de una lectura, un precio o un producto, dilo.
4. **Secretos:** viven en `.env` (ignorado por git). No los escribas en documentos, chats ni commits.
5. **ERP:** `develop` despliega a producción; sigue su flujo de ramas y specs.
6. **Git:** sin commit ni push si no te lo piden. Nunca líneas de atribución de IA.
7. Antes de generar contenido, revisa en iCloud `Contenido con IA por dias completos/` y `REGISTRO_PUBLICACIONES.md` para no repetir.
8. **Memoria del negocio (en dos lados):** cuando Danny pida recordar una regla, guárdala en **los dos lugares**, para que si uno se pierde quede el otro: (a) en este proyecto, en la skill que corresponda (o `NEGOCIO.md` si es un dato del local, o este archivo si es general); y (b) en el MCP `memory` (archivo `~/Documents/Configuraciones/memory_global_mcp_backup/memoria_ia.jsonl`), con sus herramientas y sin editar el archivo a mano. Amplía lo que ya exista en vez de duplicarlo, y si una regla cambia o se borra, hazlo en ambos. Los recordatorios temporales (ej. un pedido pendiente) van solo en el MCP. Consulta ambos antes de trabajar con facturas, costos o ventas; si se contradicen, pregunta.

## 4. Archivos de esta carpeta

- `scripts/` — ventas y horas (leen credenciales de `.env`).
- `catalogo_cache.json`, `diccionario_alias.json`, `DICCIONARIO_ALIAS.md`, `PRODUCTOS_POR_CREAR.md` — **no moverlos**: los scripts usan rutas fijas.
- `rrss/` — calendario semanal y clasificación de material para TikTok.
- `tmp/` — archivos temporales.
- [`GUIA.md`](GUIA.md) — guía para la persona: qué escribir para pedir cada cosa.

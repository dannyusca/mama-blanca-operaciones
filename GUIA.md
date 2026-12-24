# Guía rápida: qué escribirle al agente

Abre siempre el agente **en esta carpeta** y copia una frase. Sirve igual en Claude, Codex y Antigravity.

| Quiero… | Escribe | Adjunta |
|---|---|---|
| Registrar ventas | "Usa la skill ventas-diarias. Ventas del [fecha]." | Fotos del cuaderno |
| Cargar una factura | "Usa la skill facturas-inventario con esta factura." | Foto de la factura |
| Saber qué publicar | "Usa contenido-diario-rrss: ¿qué publico el [día]?" | — |
| Idea para armar en Canva | "Usa publicidad-banners-productos con esta foto." | Foto del producto |
| Post o reel terminado | "Quiero un [post/reel] terminado en HyperFrames sobre [tema]. Sigue la recepción de pedido." | Fotos |
| Cambiar el sistema | "En el ERP quiero [cambio]. Empieza por la spec." | Capturas si hay |

## Consejos
- Una tarea por conversación.
- Si el agente no encuentra la skill, dile: "lee AGENTS.md y abre el SKILL.md que corresponda".
- Antes de confirmar ventas o facturas, revisa las filas con ⚠️.
- Si necesita otra carpeta (iCloud, HyperFrames, ERP) y no tiene acceso, agrégala a la sesión.
- ¿Cambió el horario o el teléfono? Pide: "actualiza NEGOCIO.md".

## En un equipo nuevo
Copia `.env.example` como `.env` y completa el usuario y la contraseña del CRM.

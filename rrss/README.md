# 📂 Carpeta `rrss/`

Todo lo relacionado a redes sociales (TikTok, Facebook, Instagram) vive aquí, separado de los archivos operativos de inventario/ventas que están en la raíz del proyecto (`catalogo_cache.json`, `diccionario_alias.json`, etc. — esos no se tocan porque los scripts de ventas los leen con ruta fija).

## Estructura

- **`CALENDARIO_CONTENIDO_SEMANAL.md`** — el calendario base: qué tipo de contenido va cada día de la semana, por plataforma, con los horarios sugeridos. Es el documento de referencia fijo, se actualiza cuando cambie la estrategia, no cada semana.
- **`TRIAGE_CONTENIDO_TIKTOK.md`** — clasificación pieza por pieza de qué material (de la carpeta de iCloud) es seguro para TikTok, necesita edición, o es solo para Meta. También es un documento de referencia fijo.

## Dónde vive el contenido generado día a día

El contenido ya armado (tanda por tanda) y el registro de lo publicado **ya no están aquí** — se movieron a `Mamá Blanca Liquor Store - iCloud/Contenido con IA por dias completos/`, junto al resto del banco de videos/imágenes, para que el usuario tenga todo en un solo lugar al ir subiendo cosas. Esta carpeta `rrss/` se quedó solo con los dos documentos de referencia fija de arriba.

## Dónde vive el resto del banco de contenido

Los videos e imágenes en sí (no este texto) están en:
`Mamá Blanca Liquor Store - iCloud/01_LISTO_PARA_TIKTOK` a `06_NO_PUBLICAR_TERCEROS`
(ver `README_ORGANIZACION.md` ahí para el detalle).

## La skill que usa todo esto

`.agents/skills/contenido-diario-rrss/SKILL.md` — se activa cuando piden "qué publico hoy", "arma el contenido de la semana", etc.

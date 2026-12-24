---
name: contenido-diario-rrss
description: >-
  Guía y protocolo para generar el contenido diario de redes sociales (TikTok,
  Facebook, Instagram) de Mama Blanca Liquor Store: qué publicar cada día, con
  qué pieza del banco de contenido o qué concepto nuevo, prompt de imagen para
  IA (Gemini / Nano Banana) para recrear en Canva, hashtags vigentes y
  descripción por plataforma. Úsala cuando el usuario pregunte "qué publico
  hoy", "dame el post de [día]", "arma el contenido de la semana" o "necesito
  una imagen/video para publicar".
---

# 📲 Skill: Contenido Diario RRSS (Mama Blanca Liquor Store)

> **Horario:** ver [`NEGOCIO.md`](../../../NEGOCIO.md). El local **no abre los domingos**: un post de domingo nunca invita a visitar ese día.

## Fuentes que hay que consultar SIEMPRE antes de responder

1. `rrss/CALENDARIO_CONTENIDO_SEMANAL.md` — qué tipo de contenido corresponde a ese día por plataforma y el horario sugerido.
2. `rrss/TRIAGE_CONTENIDO_TIKTOK.md` — clasificación pieza por pieza de qué es seguro para TikTok.
3. `Mamá Blanca Liquor Store - iCloud/Contenido con IA por dias completos/` — **carpeta de trabajo activa**: ahí vive el contenido ya generado (un archivo por tanda, `YYYY-MM-DD_descripcion.md`) y el registro de lo que el usuario ya publicó (`REGISTRO_PUBLICACIONES.md`). Revisar ambos antes de generar de cero, para no repetir ideas ni pisar lo que ya está publicado.
4. Carpetas de contenido reorganizadas en iCloud (`Mamá Blanca Liquor Store - iCloud/`):
   - `01_LISTO_PARA_TIKTOK/` — publicable en TikTok tal cual (una vez verificado, ver regla de oro abajo)
   - `02_TIKTOK_POR_EDITAR/` — buen gancho pero necesita re-edición antes de TikTok
   - `03_SOLO_META_WHATSAPP/` — flyers con producto/precio, exclusivo Facebook/Instagram/WhatsApp
   - `04_RECURSOS_DE_DISENO/` — logos, recortes, QR, plantillas (insumos, no publicaciones)
   - Ver `README_ORGANIZACION.md` ahí para el detalle completo.

## ⚠️ Regla de oro — VERIFICAR SIEMPRE antes de recomendar un video existente, nunca confiar en el nombre del archivo

Se descubrió (sesión 2026-09-24) que la serie completa **"[Día] con [Letra] de..."**, que parecía el formato ganador de la cuenta por las vistas reales del perfil, en realidad tiene en **todas** las piezas revisadas hasta ahora una **botella de Corona en primer plano** dentro del meme del gato, más un caption tipo "y me dan ganas de tomar 🍺" — exactamente el patrón de "alcohol como solución emocional" que TikTok penaliza. Es decir: el formato *estructural* (falso chat de WhatsApp con nota de voz + 2 memes + caption) es bueno y reciclable, pero el *contenido* de esas piezas puntuales no sirve tal cual.

**Antes de recomendar reusar cualquier video existente para TikTok:**
- Si es `.mp4` y no se verificó antes en esta carpeta de proyecto (revisar si ya hay una nota al respecto), extraer 2-3 fotogramas con ffmpeg (ya instalado en este Mac) y mirarlos:
  ```bash
  ffmpeg -y -ss 4 -i "<ruta del video>" -vframes 1 "<salida>.png"
  ffmpeg -y -ss 8 -i "<ruta del video>" -vframes 1 "<salida2>.png"
  ```
  Luego abrir esos PNG con el visor de imágenes antes de decir "este video sirve".
- Si es una imagen, abrirla directamente.
- Si ya está marcado como verificado en `TRIAGE_CONTENIDO_TIKTOK.md` con 👁️, no hace falta repetir.

## Flujo de trabajo cuando piden "¿qué publico hoy/el [día]?"

### 1. Identificar día y plataforma(s) pedidas
Si no lo dicen, asumir las tres: TikTok, Facebook, Instagram.

### 2. Buscar contenido existente reutilizable
Revisar `01_LISTO_PARA_TIKTOK` (TikTok) o `03_SOLO_META_WHATSAPP` (FB/IG) por tema/día. **Verificar visualmente antes de ofrecerlo** (regla de oro arriba). Si lo que existe no sirve, ir al paso 3.

### 3. Si no hay nada limpio, proponer contenido nuevo

**Para TikTok (video):** dar un concepto corto y accionable:
- Gancho de los primeros 2 segundos.
- Estructura sugerida: se puede seguir usando el formato de "chat de WhatsApp falso" (ya saben editarlo en CapCut) — nota de voz + 2 imágenes de reacción + caption — pero **reemplazando cualquier meme que tenga botella/lata visible** por uno genérico de la situación del día (sin producto).
- **Mecánica de "[Día] con [Letra] de..." (aclarada 2026-09-24):** el formato real es elegir una canción cuyo título empiece con la letra del día como música/reveal (ej. jueves → una canción que empiece con J), no necesariamente el chat falso. Ver tabla de canciones de referencia más abajo — son sugerencias con más de 1 año en el mercado (fuera de derechos de autor recientes discutibles, populares y reconocibles), **hay que confirmar con el usuario o revisando la app si sigue gustando esa semana**, y nunca escribir la letra de la canción en el caption/texto en pantalla (solo el título y el artista, para no reproducir letras con derechos de autor).
- Duración sugerida: 15-30s.
- Aplicar siempre el diccionario anti-censura: nunca "cerveza/trago/licor/botella/biela" en texto en pantalla ni en el caption.

#### Tabla de referencia — canciones por letra del día (vallenato/bachata/reggaetón/clásicos muy reconocidos)

| Día | Letra | Opción A | Opción B |
|---|---|---|---|
| Lunes | L | "La Bebé" — Yng Lvcas x Peso Pluma (reggaetón) | "La Diabla" — Romeo Santos (bachata) |
| Martes | M | "Me Porto Bonito" — Bad Bunny x Chencho Corleone (reggaetón) | "Me Rehúso" — Danny Ocean (bachata-pop) |
| Miércoles | M | "Me Niego" — Reik, Ozuna, Wisin (bachata) | "Mi Niña Bonita" — Chino y Nacho (urbano/pop) |
| Jueves | J | "Juré" (bolero clásico, hay versiones vallenato) — el que dio el usuario | "Jeepeta (Remix)" — Nio García, Anuel AA, Myke Towers, Brray, Juanka (reggaetón) |
| Viernes | V | "Vivir Mi Vida" — Marc Anthony (salsa, alta energía) | "Vete" — Bad Bunny (reggaetón) |
| Sábado | S | "Súbeme la Radio" — Enrique Iglesias, Descemer Bueno, Zion & Lennox (reggaetón) | "Sobredosis" — Romeo Santos x Ozuna (bachata) |
| Domingo | D | "Dákiti" — Bad Bunny x Jhay Cortez (reggaetón, ritmo tranquilo) | "Despacito" — Luis Fonsi x Daddy Yankee (clásico reconocible) |

Esta tabla es un punto de partida, no una lista cerrada — el usuario puede tener otras canciones favoritas que empiecen con esa letra. Si se usa una canción específica, verificar en el sonido de TikTok que el audio esté disponible/no bloqueado en Ecuador antes de grabar.

**Para Facebook/Instagram (imagen):** generar un prompt de imagen en inglés listo para pegar en Gemini / Nano Banana, siguiendo esta guía de marca confirmada visualmente en las piezas reales de Mama Blanca:
- Paleta: verde oscuro + dorado/blanco, fondo fotográfico realista (no ilustración/caricatura).
- Logo: insignia circular "Mama Blanca Liquor Store — Premium Quality" — **no pedirle a la IA que dibuje el logo**, dejar espacio vacío arriba a la izquierda para pegarlo después en Canva (así no sale deformado ni con texto mal escrito).
- Tipografía: bold, alto contraste, blanco sobre fondo oscuro/fotográfico.
- Pie de página fijo (dejar espacio, se agrega en Canva): "Veloz entre Los Sauces y Carlos Zambrano (a una cuadra más abajo del Hospital San Juan) | Delivery: 0983552290".
- Iconos de redes + @licores.mamablanca (FB/IG) / @licoreria.mamablanca (TikTok) — dejar espacio, se agregan en Canva.

Plantilla de prompt (ajustar lo que va entre corchetes):
```
A [square/vertical 9:16/horizontal] promotional poster background photo for
a liquor store social media post. Scene: [describir la escena/tema del día,
ej. "a cozy bar counter on a rainy Thursday evening" o "a lively weekend
street scene with warm string lights"]. Warm, moody, photographic realism,
dark green and gold color palette matching a premium liquor store brand.
Leave empty negative space in the top-left corner for a logo badge and
empty space at the bottom third for text and an address — no text, no
logos, no readable brand names anywhere in the image.
```

### 4. Hashtags — cómo conseguir los realmente virales

**Ninguna búsqueda web da datos 100% en vivo de TikTok** (los artículos que salen en `WebSearch` van con días/semanas de atraso). Por eso hay dos niveles:

**Nivel 1 — lo que yo (el asistente) puedo hacer:** `WebSearch` de hashtags en tendencia esa semana para TikTok Ecuador/Latam + el género musical del día, como punto de partida razonable, dejando claro que es orientativo.

**Nivel 2 — lo que el usuario puede verificar él mismo en <1 minuto (más preciso, datos oficiales de TikTok):**
1. Entrar a `ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en` (gratis, sin necesidad de cuenta de anuncios).
2. Cambiar la región a Ecuador (si no está disponible, usar la región más cercana o "Latinoamérica"/dejar global).
3. Comparar la vista de 7 días vs 30 días — quedarse con los que están subiendo en los últimos 7 días, no los ya saturados.
4. Alternativa dentro de la app de TikTok: al crear un video nuevo, la pantalla de "Sonidos" muestra los audios en tendencia del momento; y escribir una palabra en el buscador de TikTok autocompleta con las búsquedas más populares relacionadas.
5. Decirle al asistente qué hashtags/sonido encontró ahí para afinar la recomendación final.

Cuando no se pueda verificar en vivo, usar el set base fijo de la cuenta + lo que salga en el `WebSearch`, dejando explícito que es orientativo y puede refinarse:
- **TikTok** (cero hashtags de alcohol): `#riobamba #riobambaec #humor #parati #fyp #[género musical del día] #[tendencia de la semana]`
- **Facebook/Instagram** (sí se permite producto): `#licoreria #riobamba #mamablancaliquorstore #tragos #cerveza` + los de tendencia que apliquen

### 5. Descripción/caption por plataforma
- **Facebook**: más largo, puede mencionar precio/promo, CTA directo "Visítanos", emojis moderados.
- **Instagram**: caption corto + bloque de hashtags al final, emojis más generosos.
- **TikTok**: caption muy corto (una línea), sin precio, sin CTA de compra, tono 100% humor/entretenimiento.

### 6. Entregar todo junto en un solo bloque
Qué pieza usar (o concepto nuevo) → prompt de imagen (si aplica) → hashtags por plataforma → caption por plataforma. Que se pueda copiar y usar directo.

### 7. Guardar el resultado en `Contenido con IA por dias completos/` (iCloud)
Si el usuario pide contenido para más de un día (ej. "arma la semana", "las 2 semanas"), guardar el resultado como archivo nuevo en `Mamá Blanca Liquor Store - iCloud/Contenido con IA por dias completos/` con el nombre `YYYY-MM-DD_descripcion-corta.md` (la fecha de hoy + qué días cubre, ej. `2026-09-24_2-semanas.md`). Formato: **una tabla por día** (Plataforma | Hora | Qué publicar), fácil de leer de un vistazo — no párrafos largos. Para pedidos de un solo día ("qué publico hoy") no hace falta crear archivo, basta con la respuesta en el chat.

### 8. Registro de publicaciones — `REGISTRO_PUBLICACIONES.md`
En la misma carpeta vive `REGISTRO_PUBLICACIONES.md`, una tabla donde el usuario va marcando qué publicó realmente (puede diferir de lo planeado). Antes de generar contenido nuevo, revisar este archivo para no repetir ideas ya usadas recientemente. Si el usuario dice "ya subí el de hoy" o similar, ofrecer actualizar la fila correspondiente por él.

## Herramientas que usa esta skill
- Acceso a archivos (Bash/Read) para explorar las carpetas de contenido — ya disponible, no requiere MCP adicional.
- `ffmpeg` (ya instalado en este Mac, `/opt/homebrew/bin/ffmpeg`) para extraer fotogramas de video y verificar contenido antes de recomendarlo.
- `WebSearch` para hashtags/audios en tendencia — cambian semana a semana, nunca hardcodear.
- Opcional/bonus: el conector de Canva ya está disponible en esta cuenta de Claude Code (`generate-image`, `create-design`) — si el usuario prefiere que la imagen se genere directamente en Canva en vez de solo darle el prompt para Gemini/Nano Banana, se puede usar en vez del paso 3. Por defecto esta skill entrega el prompt de texto porque el usuario dijo que prefiere armarlo él mismo en Canva.

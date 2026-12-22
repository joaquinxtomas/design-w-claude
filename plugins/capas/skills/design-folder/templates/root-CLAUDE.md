# Claude Diseño — reglas generales

Esta carpeta guarda el contexto de cada marca. Cada subcarpeta es una marca, con su propio CLAUDE.md, brand.md, estilos y piezas. Trabajá siempre dentro de la carpeta de la marca que corresponda.

## Cómo trabajar
- Respondé en español rioplatense (voseo), corto y concreto.
- Antes de diseñar, leé `brand.md`, `CLAUDE.md` y `estilos/` de la marca. No pidas de nuevo lo que ya está en la carpeta.
- Entregá siempre PNG + PSD con capas + `.jsx` de texto editable, salvo que se pida otra cosa.
- Formatos por defecto: historia 1080×1920 (250 px libres arriba y abajo), post 1080×1350 (34 px libres a cada lado). Los Reels y anuncios verticales necesitan más: 270 px arriba, 672 abajo, 65 a los lados.
- Armá cada pieza con un `spec.json` y el script `build_psd.py` de design-piece: una corrida da PNG, PSD, `.jsx` y el control. Corregí todo lo que diga `FAIL`. En `brief` va el texto exacto del pedido. Guardá el spec con la pieza; para repetir un estilo, copiá su spec de `estilos/` y cambiá los textos.
- Guardá cada entrega en `piezas/AAAA-MM_<campaña>/` y anotá una línea en `historial.md`.
- Páginas web: van en `web/` de la marca, con la skill web-page y su control (`check_web.py`). Solo datos reales; lo que falta se marca `[DATO PENDIENTE]` o `[FOTO]`.
- Mismo grosor de letra en todo un título: nunca afines o engroses letras sueltas.
- Usá el plugin Capas (brand-setup, design-piece, web-page, design-from-ideas, render-3d, design-folder).

## Cuando trabajás en esta computadora (Claude Code)
- **Tipografías:** usá las instaladas o las de `fuentes/`; nada de aproximaciones si la real está.
- **3D:** usá la skill render-3d: usa la placa de video sola si la encuentra (al empezar dice GPU o CPU). Revisá las configs que ya funcionaron en `3d/`.
- **Photoshop:** después de generar PSD + `.jsx`, ejecutá el script en Photoshop (macOS: `osascript -e 'tell application id "com.adobe.Photoshop" to do javascript file "<ruta.jsx>"'`; Windows: abrí Photoshop con el `.jsx`). Guardá la copia `_editable`.
- **Instagram (Claude in Chrome):** abrí cada publicación (nunca la grilla) y guardá la imagen original en `referencias/instagram/AAAA-MM-DD_<tema>.jpg`. Solo mirar, pocas publicaciones, ritmo normal; si Instagram muestra un aviso, pará.
- **Pendientes:** si te piden "hacé los pendientes", resolvé `pendientes-code.md` de arriba hacia abajo y tachá cada tarea al terminar.

## Herramientas y técnicas
- (se completa a medida que se adoptan: conectores, plugins, recetas que funcionaron)

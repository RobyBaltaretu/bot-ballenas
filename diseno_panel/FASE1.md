# Rediseño del panel — fase 1: marco, tokens y componentes

**Rama:** `desarrollo/panel-premium`, sin fusionar. **Vista previa:** el front del worktree se sirvió con los datos vivos
en solo lectura (todos los POST rechazados) y sin tocar el bot ni el panel vivos. Capturas en esta carpeta.

## Sistema de diseño (tokens en `panel_web/assets/app.css`, `:root` y `:root[data-tema="claro"]`)

| Grupo | Tema oscuro (por defecto) | Tema claro |
|---|---|---|
| Fondo / capas | `#05070b` · tarjeta `#0b0f15` · elevada `#111821` · activa `#18212c` · cristal `rgba(9,13,19,.78)` | `#f5f7fa` · `#ffffff` · `#f0f3f7` · `#e6ebf2` |
| Texto | `#e6edf3` · `#9ba8b5` · `#7f8c99` (todos ≥ 4,5:1) | `#0b1220` · `#4a5768` · `#5b6878` |
| Acento (interacción y «vivo») | cian `#6fd6ff` → `#34b6ee` | `#0a7fbf` |
| Semánticos fijos | verde `#3ddc97` · rojo `#ff6b5e` · ámbar `#f2b84b` · **violeta `#b5a1ff` = hipotético / sombra** | `#0b7f45` · `#c42f22` · `#8a4a00` · `#6247c9` |
| Forma | radios 10 / 14 / 18 px · rejilla de 8 px (`--e1`…`--e7`) | igual |
| Movimiento | 150 ms / 220 ms, curva `cubic-bezier(.2,.8,.2,1)`; todo se apaga con «reducir movimiento» | igual |
| Tipografía | sans del sistema (Segoe UI Variable en Windows, SF en Apple); **mono tabular para todas las cifras** | igual |

## Qué cambia

- **Cabecera de cristal**, con un filo degradado cian a verde, marca con halo y reloj UTC en cápsula.
- **Píldora «En vivo»** con un pulso. «Sin señales» se queda roja y fija.
- **Contadores que destellan** en verde si suben y en rojo si bajan (`cifraViva`). En el móvil van en una fila
  deslizable.
- **Cinta LIVE** de teletipo: insignia con el punto que late, separadores ◆ y destello en cada evento nuevo.
- **Menú lateral** con indicador cian luminoso en la sección activa, insignias en píldora y punto «vivo» que late.
- **Barra inferior del móvil:**
  - cristal con desenfoque;
  - 4 secciones;
  - indicador superior de la sección activa;
  - objetivos táctiles de al menos 52 px;
  - respeta `safe-area`.
- **Componentes:**
  - tarjetas con filo superior y elevación al pasar el ratón;
  - tablas con cabecera en versalitas mono, que en el móvil pasan a tarjetas;
  - control segmentado de pestañas, pegado arriba con cristal;
  - botón primario cian, avisos y atención con barra lateral de color;
  - esqueleto de carga en vez de «Cargando…» suelto;
  - diálogo de ayuda de cristal;
  - chip nuevo `hipo` (violeta) para lo hipotético.
- **Responsive:**
  - hasta 860 px, móvil o tableta estrecha con barra inferior;
  - entre 861 y 1180 px, lateral compacto;
  - por encima de 1600 px, modo «sala» más amplio.
- **Fuera ~330 líneas de CSS muerto**, de vistas retiradas en P09: Mesa, núcleo 3D, Ceto, Parte del mar y Sónar.
- **Fallo heredado arreglado:** la regla `.marca` de los marcadores del carril de Operaciones no llevaba prefijo y
  sacaba el logotipo de su sitio (pisaba la cinta). Ahora va con el prefijo `.carril .marca`.

## Qué NO cambia

- Rutas, API y comandos.
- La lógica de las vistas.
- `panel.py`: el backend no se ha tocado.
- La CSP: no hay recursos externos ni estilos en línea, y no aparece ningún error en la consola.
- Las pruebas: 1311 OK.

## Pendiente

- **Fuente propia (Inter, opcional).** Alojarla en `assets/` exige dos cosas:
  - descargar los archivos `woff2` (licencia OFL, unos 300 KB);
  - añadir `.woff2` a los tipos que sirve `panel.py`, que hoy solo sirve js, css y svg.

  Necesita tu visto bueno.
- **Fases siguientes:**
  - 2: Inicio y Operaciones;
  - 3: Evidencia;
  - 4: Agresiva y Carry;
  - 5: Salud y Configuración;
  - 6: pulido.

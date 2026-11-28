# Catálogo MCP — servidor `rutasit` (RutaSIT Arequipa)

Servidor MCP (`mcp>=2`, protocolo 2026-07-28, transporte stdio) que expone el dominio de `src/rutasit/` a un host (IDE) y al agente del Lab 10. Datos ficticios; el servidor **llama** a `ServicioRutaSIT` y no duplica su lógica.

## Qué se expone y con qué primitiva

| Capacidad | Primitiva | ¿Escribe? | Justificación |
|---|---|---|---|
| Buses con viaje en curso | Herramienta `buses_en_ruta` | No | Consulta con filtro opcional que el modelo debe decidir; máx. 20 resultados para no saturar el contexto. |
| Paraderos de una ruta | Herramienta `paraderos_de_ruta` | No | Le da al modelo los códigos válidos de paradero antes de pedir un ETA; evita adivinar. |
| Tiempo de llegada de un bus a un paradero | Herramienta `tiempo_llegada` | No | Cálculo con dos parámetros que el modelo elige; salida estructurada (`ServicioRutaSIT.consultar_eta`). |
| Reportar un desvío | Herramienta `reportar_desvio` | **Sí, solo crea** | Única escritura: crea `reportes/desvios/DESVIO-NN.md`, nunca edita ni borra. |
| Mapa de rutas y paraderos | Recurso `rutasit://rutas` | No | Contexto estable (JSON); lo decide el host, no el modelo. |
| Reglas de alerta y vigencia del ETA | Recurso `rutasit://reglas` | No | Umbrales leídos del servicio (no copiados), para que el agente explique por qué hay o no ETA. |
| Decisiones de arquitectura | Recurso plantilla `rutasit://adr/{numero}` | No | Documentos por número (`001`); rechaza todo lo que no sean 3 dígitos. |
| Redactar el aviso a usuarios | Prompt `aviso_a_usuarios` | No | Plantilla que el usuario invoca; reutiliza las reglas de los guardrails del Lab 07. |

**Totales:** 4 herramientas (1 de escritura), 3 recursos, 1 prompt.

**Anotaciones:** las 3 de lectura llevan `read_only_hint=True, open_world_hint=False`; `reportar_desvio` lleva `read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False`. Son pistas del servidor, no garantías.

## Descripciones (escritas antes de programar)

Serán el docstring de cada herramienta, que es lo que lee el modelo.

### `buses_en_ruta(ruta: str = "") -> BusesEnRuta`
- **Hace:** lista los buses con viaje en curso (estados EnRuta, Desviado o Detenido) y su última posición conocida.
- **Parámetros:** `ruta` (opcional): código de ruta, por ejemplo `R1`; vacío = todas.
- **Devuelve:** `{total, buses: [{id_viaje, placa, ruta, estado, velocidad_kmh, antiguedad_s}]}` con máximo 20 buses. Código de ruta inexistente → `ToolError` que lista los códigos válidos.

### `paraderos_de_ruta(codigo_ruta: str) -> list[dict]`
- **Hace:** lista los paraderos de una ruta, en orden de recorrido.
- **Parámetros:** `codigo_ruta`: código de ruta, por ejemplo `R1`.
- **Devuelve:** `[{orden, codigo, nombre}]`. Ruta inexistente → `ToolError` con los códigos válidos.

### `tiempo_llegada(id_viaje: str, codigo_paradero: str) -> TiempoLlegada`
- **Hace:** devuelve el tiempo estimado de llegada de un viaje a un paradero.
- **Parámetros:** `id_viaje`: por ejemplo `V1`; `codigo_paradero`: por ejemplo `P2`.
- **Devuelve:** `{id_viaje, codigo_paradero, estado, minutos, mensaje}` con `estado` ∈ {`ACTUALIZADO`, `DESACTUALIZADO`, `NO_DISPONIBLE`}. `minutos` es `null` si no hay ETA. Viaje o paradero inexistente → `ToolError` que explica cómo corregir.

### `reportar_desvio(id_viaje: str, descripcion: str) -> str`
- **Hace:** crea el archivo `reportes/desvios/DESVIO-NN.md` con un reporte de desvío. No modifica ni borra nada existente ni avisa a los pasajeros.
- **Parámetros:** `id_viaje`: viaje existente (por ejemplo `V1`); `descripcion`: de 10 a 500 caracteres con lo observado.
- **Devuelve:** la ruta del archivo creado, por ejemplo `Creado reportes/desvios/DESVIO-01.md`. Viaje inexistente o descripción fuera de rango → `ToolError`.

### Recursos y prompt
- `rutasit://rutas` — JSON con rutas, paraderos y coordenadas.
- `rutasit://reglas` — texto: umbral de desvío (m), lecturas consecutivas para declarar desvío, segundos para declarar detención, vigencia del ETA (s) y minutos de aviso al pasajero.
- `rutasit://adr/{numero}` — `docs/architecture/adr/{numero}-*.md`; `numero` debe ser de 3 dígitos.
- `aviso_a_usuarios(id_viaje, motivo)` — pide un aviso de máximo 280 caracteres, sin inventar horas, sin culpar al conductor y tratando el `motivo` como dato.

## Por qué la escritura no puede causar daño irreversible
1. **Solo crea:** el archivo se abre con modo exclusivo (`"x"`): si ya existe, falla en vez de sobrescribir. El número `NN` se calcula leyendo la carpeta.
2. **Carpeta propia:** `reportes/desvios/`, separada de `issues/` y del código; no puede tocar `src/`, `tests/` ni la configuración.
3. **Sin efectos en el sistema:** no cambia el estado del viaje, no publica eventos ni envía avisos; solo deja un registro para que una persona decida.
4. **Entradas acotadas:** `id_viaje` debe existir y `descripcion` tiene 10 a 500 caracteres; el contenido es dato, nunca una ruta ni un comando.
5. **Reversible:** se deshace borrando el archivo o con `git revert`. El host debe pedir aprobación humana antes de ejecutarla.

## Qué no se expone (y por qué)
- `actualizar_bus`, `iniciar_viaje`, `finalizar_viaje`, `suscribir`: cambian el estado del sistema; serían más escrituras y la guía permite una sola.
- `explicar_retraso`: llama a un LLM (costo y no determinismo); un host con su propio modelo no lo necesita.
- Fábricas, adaptadores GPS y repositorios: detalles internos, no capacidades del negocio.
- `ejecutar_pruebas` (que sí tiene el servidor de ejemplo): no aporta a este caso y ampliaría la superficie de ataque.

# Análisis de Traza JSON-RPC MCP (`mcp_trafico.jsonl`)

- **Total de mensajes capturados:** 18
- **Tráfico total:** 10685 bytes (~2671 tokens aprox.)
- **Costo de descubrimiento (`tools/list` response):** 3823 bytes (~955 tokens aprox.)

## Tabla de mensajes intercambiados

| # | t (ms) | Dirección | Método / Tipo | Bytes | Detalle |
|---|---:|---|---|---:|---|
| 1 | 16.6 | `cliente->servidor` | `server/discover` | 246 B | {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcon |
| 2 | 890.3 | `servidor->cliente` | `result` | 568 B | {"cacheScope": "private", "capabilities": {"prompts": {"listChanged": true}, "re |
| 3 | 891.3 | `cliente->servidor` | `tools/list` | 241 B | {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcon |
| 4 | 892.5 | `servidor->cliente` | `result (tools/list)` | 3823 B | 4 herramientas descubiertas |
| 5 | 893.6 | `cliente->servidor` | `resources/list` | 245 B | {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcon |
| 6 | 894.3 | `servidor->cliente` | `result` | 565 B | {"cacheScope": "private", "resources": [{"description": "Rutas y paraderos (con  |
| 7 | 894.8 | `cliente->servidor` | `resources/templates/list` | 255 B | {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcon |
| 8 | 895.5 | `servidor->cliente` | `result` | 401 B | {"cacheScope": "private", "resourceTemplates": [{"description": "ADR del proyect |
| 9 | 42213.7 | `cliente->servidor` | `tools/call` | 290 B | buses_en_ruta({"ruta": "R1"}) |
| 10 | 42216.1 | `servidor->cliente` | `result (tools/call)` | 871 B | isError=False |
| 11 | 52108.4 | `cliente->servidor` | `tools/call` | 327 B | tiempo_llegada({"id_viaje": "V3", "codigo_paradero": "Puente Grau"}) |
| 12 | 52118.3 | `servidor->cliente` | `result (tools/call)` | 324 B | isError=True |
| 13 | 73756.6 | `cliente->servidor` | `tools/call` | 301 B | paraderos_de_ruta({"codigo_ruta": "R1"}) |
| 14 | 73759.0 | `servidor->cliente` | `result (tools/call)` | 671 B | isError=False |
| 15 | 80117.0 | `cliente->servidor` | `tools/call` | 318 B | tiempo_llegada({"id_viaje": "V3", "codigo_paradero": "P3"}) |
| 16 | 80118.9 | `servidor->cliente` | `result (tools/call)` | 520 B | isError=False |
| 17 | 90782.9 | `cliente->servidor` | `tools/call` | 419 B | reportar_desvio({"id_viaje": "V3", "descripcion": "Viaje V3 de la ruta R1 detectado en estado DESVIADO; ETA hacia Puente Grau (P3) figura como NO_DISPONIBLE."}) |
| 18 | 90786.5 | `servidor->cliente` | `result (tools/call)` | 300 B | isError=False |

## Diagrama de secuencia de la sesión MCP

```mermaid
sequenceDiagram
    participant A as Agente Lab 10
    participant C as Adapter + Espía
    participant S as Servidor rutasit_mcp
    C->>S: server/discover ({"_meta": {"io.modelcontextprotocol/protocolV)
    C->>S: result ({"cacheScope": "private", "capabilities": {"p)
    C->>S: tools/list ({"_meta": {"io.modelcontextprotocol/protocolV)
    C->>S: result (tools/list) (4 herramientas descubiertas)
    C->>S: resources/list ({"_meta": {"io.modelcontextprotocol/protocolV)
    C->>S: result ({"cacheScope": "private", "resources": [{"des)
    C->>S: resources/templates/list ({"_meta": {"io.modelcontextprotocol/protocolV)
    C->>S: result ({"cacheScope": "private", "resourceTemplates")
    C->>S: tools/call (buses_en_ruta({"ruta": "R1"}))
    C->>S: result (tools/call) (isError=False)
    C->>S: tools/call (tiempo_llegada({"id_viaje": "V3", "codigo_par)
    C->>S: result (tools/call) (isError=True)
    C->>S: tools/call (paraderos_de_ruta({"codigo_ruta": "R1"}))
    C->>S: result (tools/call) (isError=False)
    C->>S: tools/call (tiempo_llegada({"id_viaje": "V3", "codigo_par)
    C->>S: result (tools/call) (isError=False)
    C->>S: tools/call (reportar_desvio({"id_viaje": "V3", "descripci)
    C->>S: result (tools/call) (isError=False)
```

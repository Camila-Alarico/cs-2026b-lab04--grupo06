# Bitácora de Ingeniería — Laboratorio 11 (MCP en RutaSIT)

## Decisiones de diseño y hallazgos clave
1. **Compatibilidad con `mcp 2.3.0` (snake_case):** Al implementar las pruebas de contrato en `test_servidor_mcp.py`, se verificó que el SDK de Python expone `input_schema`, `read_only_hint`, `is_error` y `structured_content` en `snake_case`, a diferencia de los nombres JSON-RPC en `camelCase` del cable.
2. **Validación estricta de argumentos desconocidos:** El SDK por defecto ignora parámetros extra no declarados en la firma. Se añadió validación explícita en `herramientas_mcp.py` para rechazar argumentos desconocidos con error útil y evitar consultas silenciosamente erróneas.
3. **Resistencia a traversal y sobrescritura:** El recurso plantilla `rutasit://adr/{numero}` valida estrictamente 3 dígitos (`^\d{3}$`), bloqueando rutas como `../../secretos`. Asimismo, `reportar_desvio` calcula el siguiente correlativo `DESVIO-NN.md` en disco para garantizar operaciones *append-only*.
4. **Recuperación autónoma ante errores de herramienta:** Durante la corrida interactiva (`ejecutar_agente_mcp.py`), el agente envió inicialmente el nombre del paradero (`"Puente Grau"`) a `tiempo_llegada`; al recibir `ERROR: Valores válidos: P1, P2, P3`, invocó `paraderos_de_ruta("R1")`, resolvió `P3` y completó el flujo con aprobación humana.

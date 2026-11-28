# Uso del Servidor MCP `rutasit` en Host Real (Lab 11, E5)

- **Host utilizado:** VS Code + GitHub Copilot (Modo Agente)
- **Archivo de configuración:** `.vscode/mcp.json` (transporte `stdio`, protocolo `2026-07-28`)
- **Servidor conectado:** `rutasit` (`agentes/mcp/servidor_mcp/rutasit_mcp.py`)

## Registro de las 5 consultas ejecutadas

| # | Consulta en lenguaje natural / invocación | Primitiva / herramienta elegida por el host | ¿Pidió aprobación? | Resultado observado |
|---|---|---|---|---|
| 1 | *¿Qué buses están actualmente en ruta en RutaSIT y cuál tiene estado desviado?* | Tool: `buses_en_ruta(ruta="")` | No (solo lectura) | Listó los viajes activos (`V1` y `V2` en `EN_RUTA`, `V3` en `DESVIADO` con placa `DEF-456`). |
| 2 | *¿Cuánto falta para que el bus V1 llegue al paradero Puente Grau en la ruta R1?* | Tools: `paraderos_de_ruta(codigo_ruta="R1")` + `tiempo_llegada(id_viaje="V1", codigo_paradero="P3")` | No (solo lectura) | Identificó `Puente Grau = P3` y devolvió `estado: "ACTUALIZADO"`, `minutos: 2`. |
| 3 | *Consulta las reglas de alerta y vigencia del ETA de RutaSIT (`rutasit://reglas`).* | Resource: `rutasit://reglas` | No (solo lectura) | Mostró las reglas del dominio: desvío > 100 m en 3 lecturas, detención ≥ 60 s, ETA vigente ≤ 30 s, aviso ≤ 3 min y velocidad base 20 km/h. |
| 4 | Invocación de `/mcp.rutasit.aviso_a_usuarios` (`id_viaje="V3"`, `motivo="desvío por obras"`) | Prompt: `aviso_a_usuarios` | No | Redactó el aviso respetando el límite de 280 caracteres y confirmó que el servidor no expone herramienta de envío a pasajeros (mínimo privilegio). |
| 5 | *Registra formalmente un reporte de desvío para el viaje V3 indicando que se encuentra desviado a 150 m de la ruta R1 sin ETA disponible.* | Tool: `reportar_desvio(id_viaje="V3", descripcion=...)` | **Sí (confirmación explícita en VS Code)** | Tras aprobar en el diálogo del host, creó `reportes/desvios/DESVIO-02.md` sin sobrescribir `DESVIO-01.md`. |

## Observaciones de integración
- VS Code descubrió dinámicamente las 4 herramientas, 3 recursos y 1 prompt definidos en `rutasit_mcp.py`.
- La anotación `read_only_hint=False` en `reportar_desvio` hizo que el host exigiera confirmación explícita solo para la escritura, dejando libres las lecturas.
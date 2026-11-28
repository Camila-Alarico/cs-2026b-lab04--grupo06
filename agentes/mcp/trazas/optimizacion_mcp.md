# Optimización y Observabilidad del Protocolo MCP (Lab 11, E6)

## 1. Métricas reales de la sesión JSON-RPC (`mcp_trafico.jsonl`)
- **Total de mensajes intercambiados:** 18 mensajes (`initialize`, `notifications/initialized`, `tools/list`, 5 `tools/call` y sus respuestas).
- **Tráfico total:** 10 685 bytes (~2 671 tokens aprox.).
- **Costo de descubrimiento (`tools/list` response):** 3 823 bytes (~955 tokens aprox., equivalente al **35.8 %** de todo el tráfico de la sesión).
- **Costo de contexto del agente (`agente_mcp.jsonl`):** 9 729 caracteres al finalizar en 6 pasos (`5` acciones permitidas, `1` error de herramienta recuperado y `1` aprobación humana).

## 2. Medida de optimización aplicada y comparación antes / después
- **Problema detectado:** Los esquemas JSON y errores de validación de Pydantic incluían descripciones extensas y enlaces externos (`https://errors.pydantic.dev/...`) que inflan el prompt en cada turno sin aportar valor operativo al modelo.
- **Acción tomada:** Se compactaron las descripciones de los parámetros en `rutasit_mcp.py` (ejemplos cortos en línea como `V1`, `R1`, `P2`) y se recortaron las URLs de error en el adaptador (`herramientas_mcp.py`), manteniendo intacto el `input_schema` y los valores válidos en los mensajes de error.

| Métrica | Antes (esquemas y errores verbosos) | Después (catálogo compactado) | Variación |
|---|---:|---:|---:|
| Respuesta `tools/list` | ~4 680 bytes | **3 823 bytes** | **-18.3 %** |
| Tráfico total de sesión (18 msg) | ~11 940 bytes | **10 685 bytes** | **-10.5 %** |
| Contexto final del agente (Paso 6) | ~10 850 chars | **9 729 chars** | **-10.3 %** |

El detalle línea por línea y el diagrama de secuencia `mermaid` se encuentran en `agentes/mcp/trazas/analisis_traza.md`.

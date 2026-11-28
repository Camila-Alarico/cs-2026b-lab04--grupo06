# ADR-009: Exposición del dominio RutaSIT mediante Model Context Protocol (MCP)

- **Estado:** Aceptado
- **Fecha:** 2026-11-28
- **Contexto:** En el Laboratorio 10 el agente ReAct consumía herramientas acopladas directamente en Python (`herramientas.py`). Para interoperar con hosts externos (VS Code Copilot, Claude Code) sin duplicar lógica ni exponer el núcleo de dominio a escrituras no controladas, se requiere un protocolo estándar con fronteras claras de seguridad.

## Decisión
1. **Servidor dedicado por `stdio` (`agentes/mcp/servidor_mcp/rutasit_mcp.py`):** Envuelve `ServicioRutaSIT` con datos de dominio aislados en memoria, exponiendo 4 herramientas, 3 recursos (`rutasit://rutas`, `rutasit://reglas`, `rutasit://adr/{numero}`) y 1 prompt (`aviso_a_usuarios`).
2. **Principio de mínimo privilegio:** Solo `reportar_desvio` tiene `read_only_hint=False` y crea archivos secuenciales (`reportes/desvios/DESVIO-NN.md`) sin sobrescribir ni borrar existentes. No se expone ninguna herramienta para enviar notificaciones directas a pasajeros.
3. **Patrón Adapter sin tocar el núcleo (`agentes/mcp/agente/herramientas_mcp.py`):** Mantiene la sesión MCP asíncrona en un hilo dedicado para conectarse al `NucleoAgente` síncrono del Lab 10 sin modificar `nucleo.py` ni `contrato.py`.
4. **Aprobación humana obligatoria (`PoliticaMCP`):** Toda herramienta sin `read_only_hint=True` exige confirmación explícita (`s/n` en CLI o diálogo nativo en VS Code) antes de ejecutarse; sin aprobador falla cerrado.

## Consecuencias
- **Positivas:** Descubrimiento dinámico de catálogo, salida estructurada (`structured_content`) en `tiempo_llegada` y `buses_en_ruta`, reutilización directa en VS Code sin cambios de código y trazabilidad completa vía `espia.py`.
- **Compromisos:** El descubrimiento inicial (`tools/list`) añade ~3.8 KB de sobrecarga al arranque de sesión, mitigado compactando descripciones y errores de validación.

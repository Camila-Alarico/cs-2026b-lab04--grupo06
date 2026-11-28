# RutaSIT Arequipa — Laboratorio 04: Fundamentos de arquitectura de software
Construcción de Software · EPIS-UNSA · 2026-B · Grupo 06
## Integrantes
| Nombre | Rol en el laboratorio |
|--------|------------------------|
| Camila | Trabajo individual: drivers, matriz de decisión, ADR, diagramas, bitácora y verificación de la IA |

## Caso
RutaSIT Arequipa permite seguir en tiempo real los buses del Sistema Integrado de Transporte. 300 buses envían su posición GPS cada 10 s; los pasajeros ven los buses en un mapa y consultan el tiempo estimado de llegada (ETA) a un paradero, y el operador recibe alertas de desvío o congestión. El atributo de calidad crítico es el rendimiento en tiempo real: el ETA debe actualizarse en ≤ 15 s (p95) desde la recepción del GPS. El MVP debe salir en 1 mes con un solo developer y un servidor de bajo costo.

## Arquitectura elegida
Monolito modular con ETA incremental, un solo despliegue y PostgreSQL.
```mermaid
flowchart TB
    BUS["Bus (GPS)"]
    PAS["Pasajero"]
    OPE["Operador"]
    subgraph APP["RutaSIT — Monolito modular (un solo despliegue)"]
        API["Capa de presentación: API REST<br/>(ingesta GPS con token por bus y consultas)"]
        M1["Ubicaciones<br/>(última posición y frescura)"]
        M2["ETA<br/>(cálculo incremental)"]
        M3["Alertas<br/>(desvío y congestión)"]
        M4["Rutas y paraderos"]
        INF["Capa de infraestructura: repositorios y adaptadores"]
    end
    DB[("PostgreSQL + PostGIS<br/>(un esquema por módulo)")]
    MAP["Proveedor de mapas"]
    BUS --> API
    PAS --> API
    OPE --> API
    API --> M1 & M2 & M3 & M4
    M2 -->|"consulta posición"| M1
    M2 -->|"consulta ruta"| M4
    M3 -->|"consulta posición"| M1
    M3 -->|"consulta ruta"| M4
    M1 & M2 & M3 & M4 --> INF
    INF --> DB
    PAS -.->|"tiles del mapa"| MAP
    classDef mod fill:#E8F5E9,stroke:#2E7D32,color:#000
    classDef ext fill:#F2F2F2,stroke:#7F7F7F,color:#000,stroke-dasharray: 4 3
    classDef usr fill:#FDEDEC,stroke:#C8310E,color:#000
    class M1,M2,M3,M4 mod
    class MAP ext
    class BUS,PAS,OPE usr
```
## Documentos
- [Drivers y escenarios de calidad](docs/architecture/drivers.md)
- [Matriz de decisión](docs/architecture/matriz-decision.md)
- [Bitácora de uso de IA](docs/architecture/bitacora-ia.md)
- Diagrama de la alternativa descartada (PlantUML): `docs/architecture/diagramas/alternativa.puml`
- Vista de despliegue: `docs/architecture/diagramas/despliegue.puml`

## Vista de despliegue
Por falta de tiempo para instalar Graphviz, la vista de despliegue (E6) se elaboró con un diagrama de despliegue de **PlantUML** en lugar de Python Diagrams.

![Vista de despliegue](docs/architecture/diagramas/img/despliegue.png)

## Diseño UML (Lab 05)

Continuación del Laboratorio 04 sobre RutaSIT Arequipa. Historia crítica: **HU-01, consultar el ETA del bus a un paradero** ([historia.md](docs/design/historia.md)). Los diagramas se escribieron como código (PlantUML y Mermaid) y la verificación de consistencia está en [consistencia.md](docs/design/consistencia.md).

### Máquina de estados del Viaje

```mermaid
stateDiagram-v2
    [*] --> Programado : crear viaje
    Programado --> EnRuta : iniciar() [hora de salida alcanzada]
    EnRuta --> Desviado : marcarDesviado() [distancia a la ruta mayor que umbralDesvioMetros durante N lecturas]
    Desviado --> EnRuta : reanudar() [vuelve a la ruta]
    EnRuta --> Detenido : marcarDetenido() [velocidad nula durante T segundos]
    Detenido --> EnRuta : reanudar() [velocidad mayor que cero]
    EnRuta --> Finalizado : finalizar() [llegó al último paradero]
    Desviado --> Finalizado : finalizar()
    Detenido --> Finalizado : finalizar()
    Finalizado --> [*]
```

### Diagramas y documentos
- Diagrama de clases: [clases.puml](docs/design/clases.puml) · ![Clases](docs/design/img/clases.png)
- Diagrama de secuencia: [secuencia-consultar-eta.puml](docs/design/secuencia-consultar-eta.puml) · ![Secuencia](docs/design/img/secuencia-consultar-eta.png)
- Máquina de estados: [estados-viaje.mmd](docs/design/estados-viaje.mmd)
- Diagrama de actividades: [actividades-detectar-desvio.puml](docs/design/actividades-detectar-desvio.puml) · ![Actividades](docs/design/img/actividades-detectar-desvio.png)
- Diagrama de paquetes: [paquetes.puml](docs/design/paquetes.puml) · ![Paquetes](docs/design/img/paquetes.png)
- Round-trip (código generado con IA e ingeniería inversa): [round-trip.md](docs/design/round-trip.md) y [src/rutasit/dominio.py](src/rutasit/dominio.py)
- Bitácora de IA del laboratorio: [bitacora-ia.md](docs/design/bitacora-ia.md)

## Decisiones arquitectónicas
- [ADR-001: Estilo arquitectónico](docs/architecture/adr/001-estilo-arquitectonico.md)
- [ADR-002: Polling vs WebSocket](docs/architecture/adr/002-decision.md)
- [ADR-003: Estado actual en PostgreSQL](docs/architecture/adr/003-decision.md)


## Arquitectura C4 (Lab 06)

Modelo C4 de RutaSIT Arequipa escrito como código con **Structurizr DSL**: un solo archivo, [workspace.dsl](docs/architecture/c4/workspace.dsl), del que se derivan las 5 vistas. Es coherente con el [ADR-001](docs/architecture/adr/001-estilo-arquitectonico.md) (monolito modular), con el [ADR-002](docs/architecture/adr/002-decision.md) y el [ADR-003](docs/architecture/adr/003-decision.md) (Lab 04) y con el diagrama de paquetes y la secuencia del Lab 05.

### Contexto del sistema (nivel 1)

```mermaid
graph LR
  linkStyle default fill:#ffffff

  subgraph diagram ["System Context View: RutaSIT Arequipa"]
    style diagram fill:#ffffff,stroke:#ffffff

    1["<div style='font-weight: bold'>Pasajero</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Consulta dÃ³nde estÃ¡ su bus<br />y cuÃ¡ndo llegarÃ¡ a su<br />paradero.</div>"]
    style 1 fill:#08427b,stroke:#052e56,color:#ffffff
    11["<div style='font-weight: bold'>Dispositivos GPS de los buses</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Sistema externo: rastreadores<br />de los 300 buses que reportan<br />su posiciÃ³n.</div>"]
    style 11 fill:#999999,stroke:#6b6b6b,color:#ffffff
    12["<div style='font-weight: bold'>Proveedor de mapas</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Sistema externo: provee los<br />mosaicos del mapa de<br />Arequipa.</div>"]
    style 12 fill:#999999,stroke:#6b6b6b,color:#ffffff
    2["<div style='font-weight: bold'>Operador</div><div style='font-size: 70%; margin-top: 0px'>[Person]</div><div style='font-size: 80%; margin-top:10px'>Gestiona rutas y paraderos y<br />atiende las alertas de<br />desvÃ­o.</div>"]
    style 2 fill:#08427b,stroke:#052e56,color:#ffffff
    3["<div style='font-weight: bold'>RutaSIT Arequipa</div><div style='font-size: 70%; margin-top: 0px'>[Software System]</div><div style='font-size: 80%; margin-top:10px'>Muestra en un mapa la<br />ubicaciÃ³n de los buses y<br />estima su tiempo de llegada a<br />cada paradero.</div>"]
    style 3 fill:#1168bd,stroke:#0b4884,color:#ffffff

    1-. "<div>Consulta la ubicaciÃ³n de los<br />buses y el ETA a su paradero</div><div style='font-size: 70%'></div>" .->3
    2-. "<div>Gestiona rutas y paraderos y<br />atiende alertas de desvÃ­o</div><div style='font-size: 70%'></div>" .->3
    11-. "<div>EnvÃ­a su posiciÃ³n cada 10 s</div><div style='font-size: 70%'>[HTTPS/JSON]</div>" .->3
    3-. "<div>Obtiene los mosaicos del mapa</div><div style='font-size: 70%'>[HTTPS]</div>" .->12

  end

```

### Vistas

| Vista | Qué muestra | Imagen |
|-------|-------------|--------|
| Contexto (nivel 1) | El sistema, sus usuarios y los sistemas externos | ![Contexto](docs/architecture/c4/img/structurizr-Contexto.png) |
| Contenedores (nivel 2) | PWA, API Django y PostgreSQL + PostGIS, con tecnología y protocolos | ![Contenedores](docs/architecture/c4/img/structurizr-Contenedores.png) |
| Componentes (nivel 3) | Los 4 módulos de la API (los mismos de `paquetes.puml` del Lab 05) | ![Componentes](docs/architecture/c4/img/structurizr-Componentes.png) |
| Dinámica | Flujo "consultar el ETA de un paradero" (HU-01) | ![Dinámica](docs/architecture/c4/img/structurizr-ConsultarEta.png) |
| Despliegue | Producción: dispositivo del usuario, bus, VPS y proveedor de mapas | ![Despliegue](docs/architecture/c4/img/structurizr-Despliegue.png) |

El nivel 4 (código) no se dibuja de nuevo: es el diagrama de clases del Lab 05, [clases.puml](docs/design/clases.puml).

### Documentos
- [inventario.md](docs/architecture/c4/inventario.md): elementos del modelo y su origen
- [comparacion.md](docs/architecture/c4/comparacion.md): vista dinámica frente a secuencia UML, y modelado frente a diagramación
- [revision-c4.md](docs/architecture/c4/revision-c4.md): lista de revisión oficial aplicada y hallazgos de la IA
- [explicacion.md](docs/architecture/c4/explicacion.md): explicación para un público no técnico
- [bitacora-ia.md](docs/architecture/c4/bitacora-ia.md): uso de IA en este laboratorio
- [contexto-manual.puml](docs/architecture/c4/contexto-manual.puml): el contexto escrito a mano con C4-PlantUML

### Cómo regenerar las vistas
```
cd docs/architecture/c4
./structurizr.sh validate -w workspace.dsl
./structurizr.sh export -w workspace.dsl -f plantuml/c4plantuml -o export
./structurizr.sh export -w workspace.dsl -f mermaid -o export
java -jar plantuml.jar -tpng -o ../img export/*.puml
```

## Patrones de diseño (Lab 07)

La refactorización de RutaSIT busca reducir el acoplamiento y separar las responsabilidades del servicio principal.

### Olor de código, patrón y prueba

| Olor de código | Patrón aplicado | Prueba relacionada |
|---|---|---|
| Condicionales para elegir el algoritmo ETA | Strategy | `test_las_estrategias_son_sustituibles` |
| Formatos y unidades GPS incompatibles | Adapter | `test_adapters_traducen_cada_sdk_a_la_misma_posicion` |
| Creación dispersa de implementaciones | Factory | `test_fabrica_rechaza_un_nombre_no_registrado` |
| Reglas de estado mezcladas con el servicio | State | Pruebas del ciclo de vida en `test_comportamiento.py` |
| Notificaciones acopladas al flujo principal | Observer | Pruebas de publicación y recepción de eventos en `test_patrones.py` |
| Reintentos mezclados con la integración GPS | Decorator | Pruebas de `ConReintentos` en `test_patrones.py` |
| Validaciones de respuestas de IA mezcladas | Chain of Responsibility | Pruebas de los guardrails en `test_patrones.py` |

### Métricas antes y después

Los valores se obtienen mediante Radon y se documentan en `metricas.md`.

| Métrica | Antes | Después |
|---|---:|---:|
| Complejidad ciclomática promedio de los métodos comparados | Consultar `metricas.md` | Consultar `metricas.md` |
| SLOC del archivo principal del servicio | Consultar `metricas.md` | Consultar `metricas.md` |

### Verificación

Las pruebas de comportamiento comparan la implementación original y la refactorizada. Las pruebas específicas de patrones comprueban las responsabilidades y extensiones incorporadas.

Los diagramas PlantUML se encuentran en `docs/design/`. La decisión arquitectónica se documenta en `docs/architecture/adr/005-patrones.md`.

## Diseño de la arquitectura (Lab 08)

### Árbol de utilidad

RutaSIT prioriza los siguientes atributos de calidad:

1. **Rendimiento:** mantener actualizado el ETA de los buses dentro del presupuesto establecido por QA-01.
2. **Disponibilidad:** permitir que la consulta de los demás buses continúe cuando uno pierde señal, según QA-02.
3. **Modificabilidad:** permitir agregar rutas, paraderos o cambiar el algoritmo de ETA sin modificar los demás módulos, según QA-03.
4. **Rendimiento de consultas:** atender las consultas de ETA dentro del presupuesto de QA-04.
5. **Recuperación:** restablecer el ETA después de una caída del servidor dentro del tiempo establecido por QA-05.
6. **Seguridad:** autenticar los dispositivos GPS para evitar el envío de posiciones no autorizadas, según QA-06.

### Iteraciones de diseño ADD

| Iteración | Escenario | Táctica o decisión | Evidencia | ¿Cumple? |
|---|---|---|---|---|
| 1 | QA-01: ingesta de 1200 buses | Escritura del histórico por lotes, fuera del camino crítico | Simulación M/G/c: margen de 1,30x con histórico por lotes | Sí, en la simulación |
| 2 | QA-04: 50 000 consultas de ETA por hora | Índice por paradero y caché del proxy | Simulación de consultas: p95 de 27 ms con índice y caché | Sí, en la simulación |
| 3 | QA-05: recuperación después de una caída | Priorizar la posición más reciente de cada bus y enviar las anteriores al histórico por lotes | Simulación de recuperación: aproximadamente 11,7 s | Sí, en la simulación |

Los resultados corresponden a simulaciones y no a una prueba de carga en producción. Los tiempos reales de servicio y el comportamiento del índice bajo escritura simultánea quedan pendientes de medición.

### Decisiones arquitectónicas (ADR)

- [ADR-001: Monolito modular con ETA incremental](docs/architecture/adr/001-estilo-arquitectonico.md)
- [ADR-005: Patrones de diseño adoptados y rechazados](docs/architecture/adr/005-patrones.md)
- [ADR-006: Histórico por lotes y PostgreSQL sin Redis](docs/architecture/adr/006-historico-porlotes.md)
- [ADR-007: Índice para consultas de ETA y caché del proxy](docs/architecture/adr/007-indice-y-cache-de-consulta.md)
- [ADR-008: Priorizar la posición más reciente después de una caída](docs/architecture/adr/008-prioridad-tras-reconexion.md)

### Fitness functions

Las pruebas de arquitectura y calidad se ejecutan mediante GitHub Actions en cada Pull Request y en cada push.

[Ver ejecuciones del workflow](https://github.com/Camila-Alarico/cs-2026b-lab04--grupo06/tree/main/.github/workflows)

Las fitness functions verifican los límites entre módulos y los escenarios de rendimiento, consulta, recuperación y disponibilidad definidos para RutaSIT.


### Laboratorio 09 

La tarea específica del caso RutaSIT Arequipa (generación de pruebas pytest para ETA) está en [`prompts/pruebas_eta/`](prompts/pruebas_eta/README.md). Incluye contrato JSON, dataset de ocho casos, versiones del prompt, aserciones y validación de las pruebas generadas.

## Prompt engineering (Lab 09)

El Laboratorio 09 se organiza por entregables. La Tarea A genera criterios de aceptación; la Tarea B del caso RutaSIT genera pruebas pytest para los algoritmos ETA.

### Versiones y resultados disponibles

| Tarea | Versión | Casos | Resultado | Evidencia |
|---|---|---:|---:|---|
| A — criterios | v1 | 8 | 0/8 (0 %) | `prompts/criterios/resultados.json` |
| A — criterios | v2 | 8 | 0/8 (0 %) | `prompts/criterios/resultados.json` |
| A — criterios | v3 | 8 | 8/8 (100 %) | `prompts/criterios/resultados.json` |
| B — pruebas ETA | v1 | 8 | 0/8 (0 %) | `prompts/pruebas_eta/` |
| B — pruebas ETA | v2 | 8 | 8/8 (100 %) | `prompts/pruebas_eta/` |
| B — pruebas ETA | v3 | 8 | 0/8 (0 %) | `prompts/pruebas_eta/` |


### Gráfico de resultados

```mermaid
xychart-beta
    title "Tarea A — tasa de aprobación registrada"
    x-axis [v1, v2, v3]
    y-axis "Aprobación (%)" 0 --> 100
    bar [0, 0, 100]
```

### Lecciones aprendidas

1. Un prompt necesita un contrato verificable; una respuesta que parece correcta puede no ser parseable ni ejecutable.
2. Las pruebas generadas deben apuntar a las clases reales del repositorio y reflejar su comportamiento, no inventar requisitos.
3. Un esquema JSON no basta para validar código: también se comprueba sintaxis y se restringen imports y llamadas.
4. Las grabaciones deben conservarse literalmente y los porcentajes deben salir del reporte ejecutado.
5. Una tasa alta en un dataset pequeño no demuestra resistencia a todos los ataques; se necesita ampliar los casos adversarios.

### Comandos de verificación

```bash
# Desde la raíz del repositorio
python -m pip install pytest jsonschema
PYTHONPATH=src python -m pytest -q tests
PYTHONPATH=src python prompts/pruebas_eta/validar_v3.py
npx promptfoo eval -c prompts/criterios/promptfooconfig.yaml --no-cache
npx promptfoo eval -c prompts/pruebas_eta/promptfooconfig.yaml --no-cache
```

## Laboratorio 10: Sistemas Agénticos (RutaSIT Arequipa)

Framework ReAct en `agentes/` con contrato JSON estricto, política de sandbox (`tests/` protegido), herramienta de exploración AST (`mapa_repo`), memoria de trabajo (`notas.md`), orquestación multiagente (gestor, ejecutor y revisor con compuerta determinista de pruebas) y aprobación humana por edición (`ESPERANDO_APROBACION`).

### Estructura de `agentes/`
* `agentes/agente/`: núcleo ReAct (`nucleo.py`), contrato JSON (`contrato.py`), política y sandbox (`politica.py`), máquina de estados (`estados.py`), aprobación humana (`aprobacion.py`), herramientas (`herramientas.py`) y generación de trazas/diagramas (`traza.py`).
* `agentes/agente_unico.py` y `agentes/orquestador.py`: ejecutores por consola para modo agente único y modo actor-crítico (soporta `--sin-aprobacion` y trayectorias grabadas).
* `agentes/pruebas_agente/`: suite de 59 pruebas unitarias y de integración del framework.
* `agentes/diseno/`: diagrama de estados (`estados.puml` / `estados.png`) y hoja de ruta de delegación progresiva (`delegacion.md`).
* `agentes/trazas/`: ejecuciones registradas (`.jsonl`), diagramas de trayectoria (`.mmd`) y comparativa del Issue 2 (`issue02_comparacion.md`).

### Comandos de verificación
```bash
# Pruebas del framework agéntico (59 passed)
python -m pytest -q agentes/pruebas_agente

# Pruebas del sistema RutaSIT con los 3 issues resueltos (107 passed, 1 xfailed)
python -m pytest -q tests

# Regenerar diagramas Mermaid y métricas desde las trazas
python agentes/agente/traza.py
```

## Laboratorio 11 — Servidor MCP (`rutasit`) y Conexión con Agente

Exposición del dominio **RutaSIT Arequipa** mediante **Model Context Protocol (MCP)** sobre transporte `stdio` (`mcp 2.3.0`), manteniendo el principio de mínimo privilegio y aprobación humana para operaciones de escritura.

### Estructura del módulo MCP
- `agentes/mcp/diseno/catalogo-mcp.md`: Especificación de las 4 herramientas (`buses_en_ruta`, `paraderos_de_ruta`, `tiempo_llegada`, `reportar_desvio`), 3 recursos (`rutasit://rutas`, `rutasit://reglas`, `rutasit://adr/{numero}`) y 1 prompt (`aviso_a_usuarios`).
- `agentes/mcp/servidor_mcp/rutasit_mcp.py`: Servidor MCP en Python con salidas estructuradas (`structured_content`), validación estricta de rutas/paraderos y escritura *append-only* en `reportes/desvios/DESVIO-NN.md`.
- `agentes/mcp/cliente/explorar.py` y `espia.py`: Cliente explorador y proxy JSON-RPC que registra cada mensaje en `agentes/mcp/trazas/mcp_trafico.jsonl`.
- `agentes/mcp/agente/herramientas_mcp.py` y `ejecutar_agente_mcp.py`: Patrón *Adapter* y `PoliticaMCP` que conectan el núcleo síncrono del Lab 10 al servidor MCP sin modificar `nucleo.py` ni `contrato.py`.
- `agentes/mcp/pruebas/`: Suite de contrato (`test_servidor_mcp.py`, 9 pruebas), integración (`test_agente_mcp.py`, 7 pruebas) y evidencias de MCP Inspector (`inspector.md`).
- `.vscode/mcp.json` y `agentes/mcp/uso-en-host.md`: Configuración y registro de consultas ejecutadas en VS Code + GitHub Copilot (Modo Agente).
- `docs/architecture/adr/009-integracion-mcp-rutasit.md` y `agentes/mcp/bitacora-lab11.md`: Decisión arquitectónica y bitácora de ingeniería.

### Comandos de ejecución y verificación

```bash
# 1. Ejecutar pruebas de contrato e integración MCP (16 pruebas)
python -m pytest -q agentes/mcp/pruebas

# 2. Ejecutar suite completa del proyecto (182 pruebas)
python -m pytest -q

# 3. Inspeccionar servidor visualmente con MCP Inspector
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/rutasit_mcp.py

# 4. Ejecutar agente del Lab 10 vía MCP con espía JSON-RPC y aprobación humana
python agentes/mcp/agente/ejecutar_agente_mcp.py

# 5. Generar análisis de traza JSON-RPC y diagrama de secuencia
python agentes/mcp/cliente/traza_mcp.py


## Reflexión sobre el uso de la IA
La IA es una herramienta muy útil al momento de hacer diversas actividades, siendo una de esas el crear alternativas y escoger las mejores, lo que pasa es que no podemos depender completamente de estas ya que estas suelen contener errores al momento de crear. Un ejemplo de esta ayuda fue en la creacion de este laboratorio donde se uso Claude y ChatGPT los cuales ayudaron a generar tres alternativas de estilo, a criticarlas y a redactar el código de los diagramas. Claude afirmó que su alternativa era la única que atacaba el atributo crítico y planteó una mitigación incoherente (reconstruir el estado desde PostgreSQL sin haber persistido antes los datos) cosa que era un error en lo que se buscaba; ambas lo reconocieron al criticarse a sí mismas. ChatGPT recomendó WebSocket sin considerar que la carga depende de los pasajeros conectados y no de los 300 buses. Al final siempre se necesita que una persona verifique lo que te manda para tener una mejor coherencia y un buen trabajo.


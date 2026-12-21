# Chronyx (AstraQ) — Phase 1 Architecture

## Overview

Phase 1 establishes the modular FastAPI backend foundation for Chronyx. It separates configuration, service discovery, structural graph modeling, and HTTP routing into distinct packages so future phases (live telemetry, causal RCA, LangGraph investigation, and remediation) can be layered on without refactoring core contracts.

## Module Responsibilities

- **`app/core/config.py`**: Centralizes runtime configuration via `pydantic-settings`, including CORS origins and optional startup YAML discovery path.
- **`app/core/database.py`**: Provides a thread-safe in-memory `InventoryStore` for Phase 1 service inventory state.
- **`app/discovery/parser.py`**: Parses YAML service definitions (either a top-level `services` mapping/list or a root list) and raises `ConfigurationParseError` with clear messages on invalid input.
- **`app/discovery/inventory.py`**: Normalizes raw parsed dictionaries into validated Pydantic `Service` models, enforcing unique IDs, port ranges, and defaulting `status` to `"unknown"`.
- **`app/graph/builder.py`**: Converts `InventoryResult` (or `List[Service]`) into a NetworkX `DiGraph` using the `A -> B` convention (service `A` depends on `B`), preventing duplicate edges, recording missing dependency references without fabricating nodes, and detecting structural cycles.
- **`app/graph/analyzer.py`**: Provides structural queries (direct/transitive dependencies, direct/transitive dependents, isolated services, cycle detection, upstream/downstream relationships, and graph statistics).
- **`app/graph/exporter.py`**: Converts `GraphBuildResult` into a JSON-serializable `DependencyGraphResponse` compatible with React Flow.

## Known Limitations

- The Phase 1 dependency graph represents **structural relationships only**. It does not establish causal relationships or identify runtime root causes.
- Cyclic dependencies are detected and reported, but not automatically broken.
- **`app/api/`**: Exposes versioned `/api/v1` endpoints for health, discovery, and graph inspection.

## Structural vs. Causal Scope

The Phase 1 dependency graph represents **structural relationships only**. It does not establish causal relationships or identify runtime root causes.

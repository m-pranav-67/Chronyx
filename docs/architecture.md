# Chronyx (AstraQ) — Phase 1 Architecture

## Overview

Phase 1 establishes the modular FastAPI backend foundation for Chronyx. It separates configuration, service discovery, structural graph modeling, and HTTP routing into distinct packages so future phases (live telemetry, causal RCA, LangGraph investigation, and remediation) can be layered on without refactoring core contracts.

## Module Responsibilities

- **`app/core/config.py`**: Centralizes runtime configuration via `pydantic-settings`, including CORS origins and optional startup YAML discovery path.
- **`app/core/database.py`**: Provides a thread-safe in-memory `InventoryStore` for Phase 1 service inventory state.
- **`app/discovery/parser.py`**: Parses YAML service definitions (either a top-level `services` mapping/list or a root list) and raises `ConfigurationParseError` with clear messages on invalid input.
- **`app/discovery/inventory.py`**: Normalizes raw parsed dictionaries into validated Pydantic `Service` models, enforcing unique IDs, port ranges, and defaulting `status` to `"unknown"`.
- **`app/graph/builder.py`**: Converts normalized `Service` models into a NetworkX `DiGraph`, preventing duplicate edges, recording missing dependency references, and detecting structural cycles.
- **`app/graph/analyzer.py`**: Provides structural queries (direct dependencies, dependent services, isolated services, BFS traversal, and graph statistics).
- **`app/api/`**: Exposes versioned `/api/v1` endpoints for health, discovery, and graph inspection.

## Structural vs. Causal Scope

The Phase 1 dependency graph represents **structural relationships only**. It does not establish causal relationships or identify runtime root causes.

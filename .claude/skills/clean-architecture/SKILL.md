---
name: clean-architecture
description: >
  Apply Clean Architecture layers (Entities, Use Cases, Adapters, Infrastructure)
  when creating a new module, service, repository, or API route. Activate when
  the user asks where to put a class, how to structure a feature, or when
  a new integration with an external service is being added.
---

# Clean Architecture (Robert C. Martin)

When creating or organizing a Python project (API or large script), follow the Dependency Rule:
**inner layers never import from outer layers.** Dependency arrows always point inward.

## Layers (inner to outer)

1. **Entities** (`domain/entities/`) — Core business rules, zero framework dependency. Pure Python dataclasses or classes. No FastAPI, SQLAlchemy, requests, nothing external.

2. **Use Cases / Application** (`application/use_cases/` or `domain/services/`) — Orchestrate entities to fulfill a use case. Depend only on Entities and **interfaces** (abstractions), never on concrete implementations.

3. **Interface Adapters** (`adapters/` or `interfaces/`) — Controllers, gateways, presenters. Convert data between the format use cases expect and the external format (e.g. FastAPI request → use case DTO).

4. **Frameworks & Drivers** (`infrastructure/`) — Outermost layer: database, FastAPI routers, HTTP clients, external APIs. Implement interfaces defined in inner layers.

## Practical rules

- Every dependency from outer to inner layer goes through an **abstract interface** (Protocol or ABC), implemented in the outer layer and injected into the inner one.
- Never import `fastapi`, `sqlmodel`, `chromadb` inside `domain/`. If you need to, the abstraction is in the wrong place.
- For small projects (automation scripts), apply the lightweight version: separate at least `core/` (pure logic) from `io/` (files, network, database).
- DTOs/schemas (Pydantic) live in the Interface Adapters layer, not in Entities.
- Every business rule must be testable without a database, without a network, without Docker.

## Suggested structure (FastAPI project)

```
src/
  domain/
    entities/
    services/           # pure business rules
  application/
    use_cases/
    interfaces/         # Protocols/ABCs (e.g. PriceRepository)
  adapters/
    api/                # FastAPI routers, Pydantic schemas
    repositories/       # concrete implementations (Postgres, Redis, ChromaDB)
  infrastructure/
    db/
    external_services/  # Evolution API, Ollama, YOLOv8
```

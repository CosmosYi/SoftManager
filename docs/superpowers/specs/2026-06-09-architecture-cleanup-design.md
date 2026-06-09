# Architecture Cleanup Design

## Context

SoftManager is a Vue 3 and FastAPI seat reservation system. The project already has a useful layered backend layout and a partially migrated frontend layout, but the codebase still carries several transitional structures:

- Frontend runtime routes point to `src/modules/*`, while those pages mostly re-export legacy `src/views/*` components.
- Frontend module APIs mostly re-export legacy `src/api/*` modules.
- Backend services accept repository objects typed as `InMemoryRepository`, even though runtime can use SQLAlchemy.
- `SQLAlchemyRepository` mixes ORM models, mapping functions, and multiple business-area repository methods in one large file.
- Route handlers repeatedly assemble response DTOs and sometimes reach directly into the repository for display data.

## Goals

1. Make the active frontend structure easier to understand by moving real page and API ownership toward `app / modules / shared`.
2. Make backend service dependencies depend on repository protocols instead of concrete storage implementations.
3. Reduce duplicate response mapping in route handlers without changing API response shapes.
4. Update README-level documentation so it matches the actual source tree.
5. Keep each step small enough to verify with existing tests.

## Non-Goals

- No product behavior changes.
- No database schema redesign.
- No authentication or authorization model rewrite.
- No complete persistence rewrite in one pass.
- No UI redesign.

## Approach

Use a staged cleanup, starting with low-risk structure changes.

### Stage 1: Frontend Structure Convergence

Move page component implementations from legacy `src/views/*` files into the corresponding `src/modules/*/pages/*` files. Then keep temporary compatibility exports only where tests or old imports still require them.

Move or re-home API exports so module APIs become the primary imports. The existing root `api.ts` can remain as a facade while pages are migrated.

Expected result:

- Router imports point to real module pages.
- New code no longer needs to import from `src/views`.
- Shared layout/components/types remain in `src/shared`.

### Stage 2: Documentation Alignment

Update root README and frontend/backend README sections that still describe old flat paths. The docs should describe the actual layered layout:

- Backend: `core`, `api`, `modules`, `domain`, `infrastructure`.
- Frontend: `app`, `modules`, `shared`, plus any remaining compatibility folders if not fully removed.

### Stage 3: Backend Repository Ports

Introduce repository protocol types under persistence or module ports. Services should type against protocols that describe the methods they use, not `InMemoryRepository`.

This is a type and dependency-boundary cleanup first. Both `InMemoryRepository` and `SQLAlchemyRepository` should continue to satisfy the same method contracts.

Expected result:

- Service constructors no longer import `InMemoryRepository`.
- The container can still build either storage implementation.
- Existing tests continue to pass.

### Stage 4: Route Mapping Cleanup

Add API presenter/helper functions for repeated response DTO assembly, especially reservation, room, seat, notification, and audit items. Routes should keep HTTP concerns and delegate object shaping.

Expected result:

- Route files become shorter.
- Response schemas remain unchanged.
- Tests that assert API behavior do not need updates.

### Stage 5: Persistence Decomposition

Split `SQLAlchemyRepository` only after the previous boundaries are stable. Start by extracting SQLAlchemy models and mapper functions before splitting method groups into separate repository classes or mixins.

Expected result:

- ORM model declarations are not mixed with all repository methods.
- Mapper functions are easier to test and reuse.
- The public repository object can remain compatible with the container while internals are decomposed.

## Validation

Run these after relevant stages:

```bash
cd frontend && npm test && npm run build
cd backend && python3 -m pytest -q
```

If full frontend build is blocked by unrelated existing TypeScript issues, run targeted Vitest tests and record the blocker.

## Risks

- Moving Vue files can break relative imports. Mitigation: migrate one module group at a time and run tests.
- Introducing protocols can expose hidden repository coupling. Mitigation: start with protocols matching current method usage.
- Splitting persistence can create import cycles. Mitigation: extract pure model and mapper modules first, then method groups.

## Success Criteria

- Existing API response contracts remain stable.
- Existing tests pass or any pre-existing blockers are documented.
- New backend service imports no longer depend on concrete persistence implementations.
- New frontend route targets point to real module-owned pages rather than wrappers.
- Documentation describes the actual architecture accurately.

# Technical decisions

This document summarizes decisions that materially affect the system. It is
intended to support maintenance and technical interview discussions.

## D-001 — Modular monolith

**Status:** Accepted

MunicipalData is one deployable application with explicit backend modules and a
separate frontend build. The current domain and team size do not justify the
deployment, consistency, and observability costs of microservices.

## D-002 — Python `src` layout and uv

**Status:** Accepted

Backend code is installed from `backend/src`, and `uv` owns dependency resolution
and the reproducible lockfile. This prevents accidental imports from the working
directory and keeps developer and CI environments aligned.

## D-003 — Versioned domain API

**Status:** Accepted

Business endpoints use `/api/v1`. Operational endpoints such as `/health` and
`/ready` are unversioned because they describe the running process rather than a
business contract.

## D-004 — Decimal money and UTC timestamps

**Status:** Accepted

Money is represented by `Decimal` in Python and fixed-precision `NUMERIC` in
PostgreSQL. Audit and persistence timestamps are timezone-aware UTC values.

## D-005 — Demonstration data boundary

**Status:** Accepted

Official public municipality reference data may coexist with clearly labelled
synthetic financial data. Synthetic records must never be presented as actual
government transactions.

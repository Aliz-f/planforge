# PostgreSQL transactions and concurrency

Source-ID: database-postgresql
Source-URL: https://www.postgresql.org/docs/18/mvcc.html
Reviewed: 2026-12-09

## Concurrency control {#mvcc}

PostgreSQL provides concurrent database sessions and multiversion concurrency control (MVCC). Transactions operate with visibility rules that depend on isolation level; concurrent updates may still contend or require retry.

## Transaction boundaries {#isolation}

Choose transaction boundaries around changes that must succeed together. Select isolation according to consistency needs and test conflicting updates rather than assuming every transaction prevents all race conditions.

## Client-server tradeoffs {#operations}

A client-server database requires connection configuration and database operations. In a project plan include schema migrations, connection management and tests appropriate to the workload instead of assuming persistence is complete when a driver is installed.

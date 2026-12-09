# SQLite for small applications

Source-ID: database-sqlite
Source-URL: https://www.sqlite.org/whentouse.html
Reviewed: 2026-12-09

## Local storage and simple deployment {#fit}

SQLite runs in the application process and stores a relational database in a local file. It can reduce setup and administration for local applications, prototypes and modest single-host web applications.

## Concurrent writes and limitations {#concurrency}

SQLite supports many readers but serializes write transactions within a database file. Keep writes short. Workloads with many concurrent writers, remote database access or multiple application hosts may benefit from a client-server database.

## Persistence tradeoffs {#persistence}

A local database file must be placed on durable storage and included in backup and recovery planning. Avoid treating ephemeral application storage as durable. Consider deployment topology and expected write load when selecting SQLite.

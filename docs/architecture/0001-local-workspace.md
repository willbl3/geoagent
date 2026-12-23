# 0001 • Local modular monolith

One loopback FastAPI process serves a Vite build and a read-only snapshot.
The offline planner classifies phrases, resolves the local catalog and produces
a discriminated plan. The engine revalidates plans against available resources,
executes one registered operation and serializes results. The client renders
GeoJSON, metadata and a statement derived from those results. A future provider
may supply plans through the same interface. It gets no execution privileges.

GeoPackage keeps layers together and avoids a database service. ETL stages
a complete snapshot before publishing a pointer. Metric analysis stays in
UTM zone 14N, with longitude and latitude only at the API boundary. Small
city layers allow bounded in-memory comparisons. Larger regions will require
new budgets and indexing. Changing source records can change IDs and results.

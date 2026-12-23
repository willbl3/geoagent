# GeoAgent M1 verification and release review | 2026-12-23

M1 was published to [willbl3/geoagent](https://github.com/willbl3/geoagent).
The public default branch is `main`. [Checks passed](https://github.com/willbl3/geoagent/actions/runs/51459664943)
for `b6d9dae5286aa23d9563648f7b51865f06dbfe60`. The local publisher
correction and handoff updates postdate that commit. No republish is needed.

## Dallas snapshot

The project interpreter acquired `snapshot-32qe22zp` at 22:35:23 UTC on
2026-12-23 through the actual ETL. Certificate and hostname verification
remained enabled. The earlier issuer error did not recur. No TLS changes
were needed. The current pointer, canonical input hashes, GeoPackage hash,
layer statistics and source registry are local under data/.

| Layer | Received | Retained | Validation |
| --- | ---: | ---: | --- |
| City limits | 1 | 1 | Dallas polygon covers downtown |
| Parks | 394 | 390 | Four representative points outside, 388 distinct retained names |
| Libraries | 29 | 29 | All points covered, 29 distinct names |

Field types, geometry types and source EPSG:2276 matched City metadata.
All source IDs reconciled. Transfer used EPSG:4326 and analysis used
EPSG:32614. Zero repairs, duplicate removals or missing names. Isolated
replay reproduced the attributes, geometries, counts and acquisition
timestamp. See the [GIS review](docs/data-catalog.md) for limits and rights.

| Dallas query | Verified result |
| --- | --- |
| Display parks | 390 records, 16,104.22 summed acres |
| Count parks | Same 390 IDs in the same order |
| Libraries within one mile | 29 of 29, checked with pairwise nearest points |
| Parks within two miles of Arcadia Park Branch | 11 records, 636.26 summed acres, checked by distance predicate |
| Five nearest libraries to longitude -96.797, latitude 32.776 | WGS84 and UTM rankings agree. Central was first at 0.163036 mi |

## Verification evidence

- **Offline fixtures** passed 13 pytest tests with 17 subtests, including
  topology, boundary cases, API failures and GeoPackage replay. Ruff passed.
- **Integration** covered Windows launcher preflight and `-NoBrowser` startup.
  The loopback server returned a matching catalog. For all five queries and
  an empty match, GeoJSON geometry matched the catalog and CSV values and
  order matched the results. A separate console on port 18765 with normal
  Ctrl+C handling logged application shutdown and released the port.
  Explorer double-click and automatic default-browser opening were not tested.
- **Client checks** passed ESLint, TypeScript, Vite and one Playwright Chromium
  workflow. Browser checks used real Dallas data and stubbed OSM tiles. They
  exercised selection, reference changes, all five queries, file contents,
  filtering, empty results and unsupported input. Live tiles remain untested.
- **Dependencies** included Python 3.12.16, uv 0.14.0, Node 24.24.0 and npm 11.21.3.
  Offline lock refreshes left both lockfiles byte-identical. Existing
  dependencies were reused. Only the missing headless browser and helpers
  were provisioned in the project cache. Vite warns about the large JS
  chunk and Starlette warns about its current httpx test client.
- **Release review** found 48 proposed files that passed the allowlist and Gitleaks
  directory scan, including both locks. Only data/registry.json is eligible
  under data/. No extracts, exports, bundles, caches or credentials belong
  in the repository. The initial release scan covered the proposed files.

## Reproduction and release boundary

From the project root in Windows PowerShell with Git, uv and Gitleaks on PATH,
run `.\scripts\verify.ps1 -UseExisting` to generate a fresh local verification
receipt. It checks the existing installation and snapshot without running
setup. The receipt fingerprints the proposed source files. The snapshot
has its own manifest. Recheck after changing either.

The public set includes 15 root files, one workflow, one data registry,
three documentation files, 11 frontend files, nine backend files,
five scripts and three test files. The publisher checks the exact paths,
the external GitHub identity, the new repository ID and the sole permitted
Git destination. The target is `https://github.com/willbl3/geoagent.git`.
Only the original code and documentation are offered under MIT.
The [City service review](docs/data-catalog.md#rights-boundary) supports
the source-only scope of `-RightsReviewed`. No dataset license is inferred.

The initial publisher now quotes the GitHub CLI field list for PowerShell
and checks the URL, visibility and default branch. Only its read-only final
check is appropriate against the existing repository. Keep future edits
on the normal Git review path. Redistribution of City data, derived exports
or screenshots has not been cleared.

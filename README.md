# GeoAgent

Ask a question about Dallas parks and libraries, inspect the resulting map,
and export the records behind it. GeoAgent uses a deterministic English
grammar and local GIS operations. No model key or paid service is required.

**M1 local preview.** See [STATUS.md](STATUS.md) for executed tests and
remaining release gates. [William Croteau](https://willbl3.github.io/) · MIT
for original code. Municipal data are acquired separately.

## Windows quick start

Use Windows PowerShell with **uv** available on PATH. The first setup needs
internet access and write permission in this folder. uv manages Python 3.12.
Use Node.js 24 with npm or let setup download a checksum-verified Windows x64
Node 24 distribution into .cache. No global install is performed by setup.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\Start-GeoAgent.cmd
```

Double-click **Start-GeoAgent.cmd** for subsequent sessions. It can run first
setup if prerequisites are on PATH. The browser opens at http://127.0.0.1:8765/.
Use Ctrl+C in the console to stop. Set GEOAGENT_PORT in the process environment
to choose a different unprivileged port. No .env loader is required.
To refresh only the data after setup, run `.\scripts\data.ps1 -Refresh`
and restart. The ETL uses the project Python interpreter with normal HTTPS
verification. If the refresh fails, keep the last working snapshot and check
the source and system trust configuration. To install without data use
`.\setup.ps1 -SkipData`. See the [catalog](docs/data-catalog.md) for replay.
Local layers persist under data/. Online basemap tiles are fetched by the
browser. A working WebGL browser is required for the interactive map.

## Try it

- Display public parks in Dallas.
- Libraries within one mile of a park.
- Choose a library, then ask “Parks within two miles of the selected library”.
- Click Drop pin and place it on the map, then ask “Five nearest libraries to the map pin”.
- Count parks within Dallas.

Try “parks named lake” for a literal name search. Proximity supports up to
10 miles and nearest search up to 20 sites. Distances are straight-line.
The Dallas count uses one interior point per mapped park record. Public
access and current opening status are unverified. Selecting a layer
checkbox changes visibility only. Filtering the table narrows the visible
rows. Exports contain the full last analysis, with WGS84 geometry in GeoJSON
and attributes in CSV. Open Method & sources for the plan and snapshot.

## Development

The [specification](docs/SPEC.md) and [architecture](docs/architecture/0001-local-workspace.md)
describe the typed plan, allowlist and trust boundaries. The backend uses
FastAPI, Pydantic, GeoPandas, Shapely, PyProj and Pyogrio. Vite builds the
React and MapLibre client for the same origin.

With Git, uv and Gitleaks on PATH and port 8765 free, run
`.\scripts\verify.ps1 -UseExisting` from the project root to check the installed
environment, rebuild the client once and verify the active snapshot without
reinstalling dependencies. This assumes the Playwright Chromium headless
shell is in the project browser cache. For a fresh checkout, omit
`-UseExisting` to run setup and provision the browser. Setup uses uv.lock
and frontend/package-lock.json. Verify both before release.

Local verification covers lint, fixtures, Dallas replay and spatial comparisons,
the Windows launcher, Chromium downloads and the release file scan. Browser
tests use a substitute tile image and the real local data. Run in a normal
Windows console if a sandbox denies Playwright permission to stop its server.
CI runs fixtures, lint and build checks after dependency installation.
For separate checks after setup, use the following commands.

```powershell
uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked python -m geoagent.verify
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

The maintainer-only `scripts/publish.ps1` targets a new public
`willbl3/geoagent` repository. It requires a matching verification receipt,
the reviewed 48 paths, a single initial commit and GitHub CLI access to
create repositories and push workflow files. The script checks the repository
ID and visibility, allows one Git destination and pushes only main without
force. The maintainer must verify the GitHub Actions result separately.

`-RightsReviewed` records review of this source-only release under the
[data catalog](docs/data-catalog.md). The MIT license covers original
software and documentation. It grants no rights to municipal datasets,
exports, tiles or other third-party content. Revisit the review if the
release contents change. See [SECURITY.md](SECURITY.md) and the
[roadmap](ROADMAP.md).

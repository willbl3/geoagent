# Four-week delivery plan

The first two milestones are the current scope. Later weeks are targets for
small, independently reviewed increments. Carry unfinished work forward
before opening the next milestone.

**2026-12-23.** M0 local prerequisites and M1 local integration passed.
The [verification record](STATUS.md) separates fixture and Dallas results.
The [public repository](https://github.com/willbl3/geoagent) is live and
[CI passed](https://github.com/willbl3/geoagent/actions/runs/51459664943)
on the initial main commit. Keep M2–M5 deferred.

| Target | Priority and dependency | Completion gate |
| --- | --- | --- |
| Week 1 · M0 | P0 foundation | Confirm project root and main, architecture, data contracts, rights boundary, dependencies and repository identity |
| Weeks 1–2 · M1 | P0 after M0 discovery | Complete for three layers, five queries, independent comparisons, launcher, exports, Chromium, lint and source scan. Published source only. Keep municipal data excluded. |
| Week 3 · M2 | P1 after stable M1 plans | Constrained provider adapter, explicit ambiguity handling, bounded multi-step plans. Evaluation suite rejects injection and unsupported plans. Paid calls require approval |
| Week 3 · M3 | P2 after provenance checks | Add Census and FEMA sources with vintage and coverage tests. Validate study areas and uploads. Reproduce a documented suitability score with sensitivity checks |
| Week 4 · M4 | P1 before hosted service | Compare PostGIS results against fixtures. Profile indexed queries, test cache invalidation, record timings, review access controls and keyboard accessibility |
| Week 4 · M5 | P2 after release gates | Versioned release, reviewed screenshots, walkthrough, technical case study and public demo link. Verify links from portfolio after separate authorization |

For the portfolio, prepare a static case study with methods, limitations,
screenshots cleared for reuse and a repository link. GitHub Pages can serve
that content. A live FastAPI demo needs separate backend hosting, resource
limits and a data rights review. Do not edit the portfolio in M0/M1.

Later candidates include an ArcGIS Pro toolbox, network travel times,
remote sensing and an MCP service.

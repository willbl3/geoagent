# Dallas data catalog and GIS review

Use case decisions concern mapped park records and library sites. These data
cannot establish whether a site is open, walkable, accessible or legally public.

| City of Dallas GIS source | Fields besides OBJECTID and shape | Use |
| --- | --- | --- |
| [City limits](https://gis.dallascityhall.com/arcgis/rest/services/Basemap/CityLimits/MapServer/0) | CITY | Dallas polygons dissolved for the membership test |
| [Parks](https://gis.dallascityhall.com/arcgis/rest/services/Crm_public/CrmLayers/MapServer/16) | PARK_NAME, ADDRESS, PARK_TYPE, OWNED_BY | Whole mapped polygon records, including multipart features |
| [Public libraries](https://gis.dallascityhall.com/arcgis/rest/services/Crm_public/CrmLayers/MapServer/6) | LIBRARY, ADDRESS | Point locations, no inference about closures |

The City services expose the required local geometry and attributes together.
Census place boundaries can differ by vintage. An OSM park classification
would change the definition of a park. Parcel, elevation and flood layers are
outside these questions. Source metadata was reviewed on 2026-12-23. Actual
feature dates and positional accuracy remain unknown. Do not infer a survey
date from the acquisition time.

## Rights boundary

**Release source code only.** On 2026-12-23, the City's
[CRM item metadata](https://gis.dallascityhall.com/arcgis/rest/services/Crm_public/CrmLayers/MapServer/info/iteminfo)
identified the data as informational and approximate. Its linked
[disclaimer PDF](https://gis.dallascityhall.com/documents/COD_DataDisclaimer.pdf)
returned HTTP 404. The [City Limits item](https://gis.dallascityhall.com/arcgis/rest/services/Basemap/CityLimits/MapServer/info/iteminfo)
had an empty license field. Neither item established permission to
redistribute extracts. The layer credits identify Dallas GIS Services,
Dallas Park and Recreation and the Dallas Library public website. Public
query access alone does not establish reuse rights.

The MIT license covers original project code. Only links,
field mappings and original processing logic are included for these datasets.
Download locally under the publisher's terms. Check terms again before sharing
exports, derived geometry or screenshots. No third-party datasets or tiles
belong in releases. Basemap requests follow the
[OSM tile policy](https://operations.osmfoundation.org/policies/tiles/) with
[OpenStreetMap attribution](https://www.openstreetmap.org/copyright).
Dependency licenses remain with their publishers. Generated bundles and
third-party package directories are excluded. Keep snapshots, exports and
map captures private unless the relevant rights are confirmed separately.

## Dallas check on 2026-12-23

The service field lists matched the registry, with integer object IDs,
text attributes and the expected point or polygon geometry. The boundary
covered the downtown reference pin. All 29 library points qualified.
Of 394 park records, 390 qualified and had 388 distinct names. One of the
four excluded polygons intersected Dallas. Thirteen included records
extended beyond the boundary. These are expected consequences of selecting
by representative point and preserving full shapes.

The 16,104.22 acres are a sum of record areas. Overlap contributed about
0.08 acres beyond the polygon union. The total includes land beyond the
city and cannot measure accessible park acreage. No geometries needed
repair. No required names were missing. Two retained ownership fields were
blank. A blank or ambiguous owner does not establish public access.

## Reproduce and audit

1. Run setup or scripts/data.ps1. Use -Refresh for a new snapshot. Each query
   inventories ArcGIS object IDs before requesting at most 200 per batch.
   Requests use the registry field list and request WGS84 GeoJSON. The City
   advertises Texas North Central NAD83 in US survey feet (EPSG:2276).
   ArcGIS performs the first conversion. Its datum transformation is not
   independently controlled. The snapshots store canonical feature JSON and
   SHA-256 digests. Refreshes can span source edits.
2. Check data/current and the corresponding data/snapshot-*/manifest.json.
   The ETL rejects incomplete ID sets, missing fields, null geometries, unexpected
   types, implausible coordinates and invalid results. Shapely structure repair
   can alter rings. Review repair counts before interpreting results. A park
   without a name displays its ID. A missing branch or city name fails the load.
   Null optional attributes stay null. Deduplication keeps the first sorted
   ID for an identical normalized geometry and name. Distinct shapes sharing
   a park name are separate records. IDs may change on refresh.
3. In WGS84 UTM zone 14N, Dallas must cover a park's representative point
   or the library point. Boundary contact qualifies. Whole park areas can
   extend outside Dallas. Sum of record acres can double count overlaps.
   The reference location (-96.797, 32.776) must fall inside the city.
   Distances measure planar separation to the entire feature. Holes are
   excluded. Touching or overlap gives zero. The threshold includes equality
   with 1e-8 m numerical slack. One international mile is 1,609.344 m.
   One international acre is 4,046.8564224 m². Comparisons precede rounding.
4. Run `uv run --locked python -m geoagent.verify`. It compares nearest-join
   membership with pairwise nearest points, checks point-to-park results
   with a distance predicate, and compares UTM distances to ellipsoidal WGS84
   distances from the reference pin (0.1% or 5 cm tolerance, whichever is larger).
   A top-five ordering difference requires review. On this snapshot all five
   positions matched and the maximum relative distance difference across
   the 29 sites was 0.0174%. This check applies to the reference pin.
   The verifier also replays the hashed inputs in a temporary directory
   and compares layers without switching the active snapshot.
5. For a replay use `.\scripts\data.ps1 -Replay .\data\snapshot-EXAMPLE`
   with the actual saved folder. Preserve the lockfiles, code revision and
   snapshot. The active process loads once, so restart after refresh.
   Replays reproduce analytical content. File hashes can differ due to
   GeoPackage metadata and build timestamps.

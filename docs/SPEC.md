# GeoAgent M1 contract

William Croteau's local Dallas workspace turns a constrained English question into
a typed plan and repeatable GIS results. A user with no API account can inspect
a feature, change the reference point or library, compare layers, inspect
method and source metadata, and export the same records in CSV or GeoJSON.

| Request | Acceptance condition |
| --- | --- |
| Display public parks in Dallas | Show each qualifying park record once, with area |
| Libraries within one mile of a park | Return each library once with minimum distance at most 1,609.344 m |
| Parks within two miles of a selected library | Resolve a current library ID and use an inclusive threshold |
| Five nearest libraries to a map point | Sort by metric distance then ID and return up to five |
| Count parks within Dallas | Count the same unique records shown by the park layer |

Dallas membership uses a covered interior representative point for a park and
the actual point for a library. Preserve full park polygons. Distances measure
minimum planar separation, including zero on contact. No routing or claims of
public access. Unsupported requests and missing anchors must fail explicitly.

The local app binds to loopback. Network access is needed for installation,
source refresh and basemap tiles. No user-supplied paths, URLs, code or SQL.
A failed refresh must leave the last valid snapshot usable. Replay uses the same
snapshot and plan. Release requires locked dependencies, fixture and live
checks, browser verification, rights review and a clean secret scan.

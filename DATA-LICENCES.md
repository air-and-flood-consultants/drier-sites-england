# Data, licences and attribution

The code is Apache 2.0. The tables in `data/` are made from the open data below and are published under the same terms, which allow commercial use with
attribution. None needs an account or a key.

| Data | Publisher | Licence | Used for |
|---|---|---|---|
| [Brownfield land registers](https://www.planning.data.gov.uk/dataset/brownfield-land), 23 December 2026 | Ministry of Housing, Communities and Local Government, from councils | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | the sites |
| [Flood Map for Planning, Flood Zones](https://environment.data.gov.uk/dataset/04532375-a198-476e-985e-0579a0a11b47), as map pictures, 23 December 2026 | Environment Agency | Open Government Licence v3.0 | rivers and sea |
| [Risk of Flooding from Surface Water](https://environment.data.gov.uk/dataset/b5aaa28d-6eb9-460e-8d6f-43caa71fbe0e), as map pictures, 23 December 2026 | Environment Agency | Open Government Licence v3.0 | surface water |
| [Local planning authority outlines](https://geoportal.statistics.gov.uk/), 2019 and 2022 | Office for National Statistics | Open Government Licence v3.0 | leaving out sites filed by the wrong council |
| [OS Open Roads](https://www.ordnancesurvey.co.uk/products/os-open-roads), October 2026 | Ordnance Survey | Open Government Licence v3.0 | the walking way out of each site |
| [OS Open Rivers](https://www.ordnancesurvey.co.uk/products/os-open-rivers), October 2026 | Ordnance Survey | Open Government Licence v3.0 | where a road crosses a river, so that a bridge is "not known" |
| [Recorded Flood Outlines](https://environment.data.gov.uk/dataset/8c75e700-d465-11e4-8b5b-f0def148f590), 23 December 2026 | Environment Agency | Open Government Licence v3.0 | testing the way out against real floods. No outline is in the tables |
| [Country outlines](https://geoportal.statistics.gov.uk/), December 2023 | Office for National Statistics | Open Government Licence v3.0 | telling which roads are in Wales and Scotland, where these flood maps stop, and which points are outside England. A simpler outline of England is in `data/england.json` |
| [Code-Point Open](https://www.ordnancesurvey.co.uk/products/code-point-open), November 2026 | Ordnance Survey | Open Government Licence v3.0 | finding a postcode. Only the middle of each postcode sector is kept |

`results/reports.csv` lists the twelve published planning documents we read, with a link to each, and `results/report_matches.csv` the sites in them that are also on a register. The documents belong to their
authors and are not copied here.

Attribution to keep if you reuse the tables:

> Contains public sector information licensed under the Open Government Licence v3.0. © Environment Agency copyright and/or database right 2026. All rights reserved.
> Some features of the flood maps are based on digital spatial data from the Centre for Ecology & Hydrology, © NERC (CEH). Contains OS data © Crown copyright and database right 2026.
> Brownfield land registers from planning.data.gov.uk © Crown copyright and database right 2026.
> Contains Royal Mail data © Royal Mail copyright and database right 2026. Contains National Statistics data © Crown copyright and database right 2026.
> Source: Office for National Statistics licensed under the Open Government Licence v3.0.

The map page draws its background from OpenStreetMap tiles, © OpenStreetMap contributors. No OpenStreetMap data is in the tables or the results.

## Where the build script looks for the downloads

```
planning/brownfield-land.csv     https://files.planning.data.gov.uk/dataset/brownfield-land.csv
planning/organisation.csv        https://files.planning.data.gov.uk/organisation-collection/dataset/organisation.csv
planning/flood/                  written by scripts/fetch_flood_maps.py, about 25 minutes, one request at a time
planning/planning_authorities.json   fetched by scripts/build_data.py the first time it runs
planning/open_roads.zip          these five are written by scripts/fetch_ways_out.py: OS Open Roads,
planning/open_rivers.zip         OS Open Rivers,
planning/countries.json          the outlines of England, Wales and Scotland,
planning/recorded_floods/        the recorded floods,
planning/flood/                  and more squares of flood map, so that every site has 5 km of map around it
```

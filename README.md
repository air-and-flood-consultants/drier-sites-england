# drier-sites-england

**Is there a site at lower flood risk for these homes?**

New homes in an area at risk of flooding must pass a sequential test: show that no reasonably available site has a lower risk. Somebody has to
look for those sites. This tool starts the search. It checks 27,300 sites on England's brownfield land registers against the official maps of flooding from rivers, the sea and
surface water, on one scale, and lists every one in your area of search with the reason it fits or does not.

- A **planning officer** gets the council's register ranked by flood risk. National guidance says councils ["may also find it helpful to keep an up-to-date register"](https://www.gov.uk/guidance/flood-risk-and-coastal-change) of such sites.
- A **developer, architect or their consultant** gets a first list before paying for a full report, and sees early if the test is likely to be hard.
- A **parish council or residents' group** can look up the sites near them and their flood risk.

[Open the map](https://air-and-flood-consultants.github.io/drier-sites-england/) · [Method](docs/METHOD.md) · [Data and licences](DATA-LICENCES.md)

> **Candidates to check, not sites found to be reasonably available.** The council decides that. And the registers are only one place to look: see the next section.

## What we found

- **29% of register sites are at high mapped flood risk**, from rivers, the sea or surface water, on more than a tenth of the site. 57% are at low risk from all of them.
- **5,794 sites are at low risk and have no permission recorded.** Another 7,908 at low risk have a permission from more than three years ago, which has probably lapsed or been started.
- **The registers alone are not enough.** We read 12 published sequential tests, officers' reports and appeal decisions. Five of them name every site they discuss: 154 entries, of which 17 were on a register. Of the 12, only 3 say
  that the register was searched. Inspectors and the Secretary of State accepted 17 sites as reasonably available, and none of those was on a register: they were fields or sites in emerging local plans. For a large scheme at the edge of a town,
  start with the council's land availability assessment instead.

### Can anything say which sites will come forward?

We tried. Of the sites without permission when first listed, 30% of those listed in 2021 and 2022 got one within three years. A small model was fitted on older sites and tested on these 908. The
Brier score measures the error of a stated chance; lower is better:

| Method | Brier score |
|---|---|
| One national rate | 0.220 |
| The council's own earlier rate | 0.224 |
| Small model: size, homes, owner, flood risk, council | 0.227 |

**Not reliably.** In this test, which we set before we saw any score, one national rate did best, and the model was 3% worse (range from 39% worse to 16% better). We then tried other ways to split the sites. The model was worse for sites listed in 2021 and better for 2022, 2023 (0.153 against 0.175 for the national rate) and sites picked at random. There may be something to find, but not enough to trust for one site, so the tool gives no chance of a site coming forward. Ask the owner.

## Why this is needed

Tests are refused and appeals lost over the search for alternatives. In Windsor and Maidenhead an officer wrote in 2025 that a report ["does not go far enough to demonstrate that"](https://rbwm.moderngov.co.uk/documents/s68790/25-02328.pdf). In
North Somerset an [inspector found sites reasonably available](https://static1.squarespace.com/static/5e7e22fea84d1844d8d7b678/t/68679a110a85f438b6ca4c51/1751620116866/Appeal+Decision+-+3343144.pdf) that the developer had ruled out (the homes were still allowed, for other reasons). In
Shropshire an [appeal was dismissed](https://www.shropshire.gov.uk/committee-services/documents/s45134/APPEAL%20DECISION%20Stanton%20Mill.pdf) partly because no search of a defined area had been made.

## Use it

Not a programmer? The [map](https://air-and-flood-consultants.github.io/drier-sites-england/) needs nothing installed. Choose a council or a postcode, and download the list as a spreadsheet. The rest is for whoever looks after your data. You
need [Python](https://www.python.org/downloads/) 3.10 or later and [Git](https://git-scm.com/downloads). Type the commands into a terminal (Terminal on a Mac, PowerShell on Windows).

```bash
pip install git+https://github.com/air-and-flood-consultants/drier-sites-england
```

**Sites within 5 km for 10 homes**, when your own site is at high risk. Every site looked at goes into the spreadsheet with its reasons. A postcode is read as the middle of its sector: half of postcodes are within 0.7 km of it, nine in ten
within 3 km. For an exact start give a latitude and longitude, such as `"52.2, 0.13"`:

```bash
drier-sites search "CB1 2AB" --km 5 --homes 10 --own-risk high --csv sites.csv
```

**A whole council** instead of a circle, or both together:

```bash
drier-sites search --council Stockport --homes 40
```

**A council's register, ranked by flood risk:**

```bash
drier-sites council Bexley --csv bexley.csv
```

You choose the area of search. For fewer than ten homes the national guidance says it would not usually go beyond the town, or the village and its neighbours. Agree it with the council first.

### With an AI assistant

The same questions are available to Claude, ChatGPT and other assistants that can use tools through the Model Context Protocol (MCP), the common way to plug a program into an assistant:

```bash
pip install "drier-sites-england[mcp] @ git+https://github.com/air-and-flood-consultants/drier-sites-england"
```

Then add a local server that runs the command `drier-sites-mcp`.

## What is new here

Consultants sell sequential test reports, and land finding services hold registers and flood maps. We did not find an open tool that:

1. puts every register site in England on one flood risk scale for rivers, sea and surface water;
2. writes down why each site was ruled out, so that a council can check the list;
3. counts how few of the sites in real searches are on a register.

If you know of one, please open an issue and we will link to it.

## Limits

- **A first list, not a sequential test.** The council's strategic flood risk assessment comes first, then allocations, land availability assessments, permissions and sites on the market.
- **Three levels cannot rank sites within a level.** The guidance looks for the lowest risk within high risk areas too. Sites at the same level as yours are listed apart, for you to compare.
- **Some sites give no number of homes.** They are kept as candidates and counted. Check them first.
- **2,190 live entries are left out** because they lie outside the council that filed them. Nearly all are in one upload by Hackney that holds other boroughs' sites. Most of these are under the right council as well, but not all.
- **Registers give a point, not a boundary.** Risk is for a circle as large as the site. For a long or crooked site the true share can differ a lot.
- **Flood defences are not counted.** Flood Zones show the land that would flood without them, and the sequential test works that way too. So most of the register in riverside London is at high risk here, behind the Thames defences.
- **Today's maps only.** Climate change, groundwater, sewers and reservoirs are not covered.
- **Registers can be old.** A site may be built, sold or tied up. Look at the date of the entry.
- **The scale is ours, not the government's.** Zone 3 and high or medium surface water count as high, zone 2 and low surface water as medium. A council may rank differently.

## Build it again

Give `<folder>` as a full path, outside the repo. [DATA-LICENCES.md](DATA-LICENCES.md) says what to download first.

```bash
pip install -e ".[build,test]"
```
```bash
python scripts/fetch_flood_maps.py --raw <folder>
```
```bash
python scripts/build_data.py --raw <folder>
```
```bash
python scripts/evaluate.py --raw <folder>
```
```bash
python scripts/make_map.py
```
```bash
pytest
```

## Licence

Code: Apache 2.0. Data: Open Government Licence v3.0, see [DATA-LICENCES.md](DATA-LICENCES.md). Made by [Air & Flood Consultants](https://www.airandfloodconsultants.co.uk), who write flood risk
assessments and sequential tests for planning applications.

# drier-sites-england

**Is there a site at lower flood risk for these homes?**

New homes in an area at risk of flooding must pass a sequential test: show that no reasonably available site has a lower risk. Somebody has to
look for those sites. This tool starts the search. It checks 27,293 sites on England's brownfield land registers against the official maps of flooding from rivers, the sea and
surface water, on one scale, and lists every one in your area of search with the reason it fits or does not. It also says whether there is a mapped dry walking way out of each site.

- A **planning officer** gets the council's register ranked by flood risk. National guidance says councils ["may also find it helpful to keep an up-to-date register"](https://www.gov.uk/guidance/flood-risk-and-coastal-change) of such sites.
- A **developer, architect or their consultant** gets a first list before paying for a full report, and sees early if the test is likely to be hard.
- A **parish council or residents' group** can look up the sites near them and their flood risk.

[Open the map](https://air-and-flood-consultants.github.io/drier-sites-england/) · [Method](docs/METHOD.md) · [Data and licences](DATA-LICENCES.md)

> **Candidates to check, not sites found to be reasonably available.** The council decides that. And the registers are only one place to look: see the next section.

## What we found

- **29% of register sites are at high mapped flood risk**, from rivers, the sea or surface water, on more than a tenth of the site. 57% are at low risk from all of them.
- **5,793 sites are at low risk and have no permission recorded.** Another 7,905 at low risk have a permission from more than three years ago, which has probably lapsed or been started.
- **The registers alone are not enough.** We read 12 published sequential tests, officers' reports and appeal decisions. Five of them name every site they discuss: 154 entries, of which 17 were on a register. Of the 12, only 3 say
  that the register was searched. Inspectors and the Secretary of State accepted 17 sites as reasonably available, and none of those was on a register: they were fields or sites in emerging local plans. For a large scheme at the edge of a town,
  start with the council's land availability assessment instead.

### Is there a dry way out?

A site can be dry and still be ringed by flooded roads. National guidance says ["access routes should allow occupants to safely access and exit their dwellings in design flood conditions"](https://www.gov.uk/guidance/flood-risk-and-coastal-change)
(paragraph 047), with limited depths of water accepted under conditions. Councils meet this in practice. In West Norfolk a [2025 committee report](https://democracy.west-norfolk.gov.uk/documents/s79576/25.00270.F.pdf) on one new
home says the site is "in Flood Zone 1 and located in a Dry Island". The emergency planner wrote that the area "during an extreme flood event could become isolated", and suggested flood warnings and an evacuation plan. The officer still recommended approval. It is better to know this before paying for a report.

So the tool looks for a walk from each site along mapped roads that stays out of Flood Zones 2 and 3, the land that rivers and the sea could flood if there were no defences. **Of the 15,667 sites at low risk, 547 have no such way out:** 519 have to cross Flood Zone 3, and 28 can keep out of mapped Zone 3 road but not out of Zone 2. For another 54 it
depends on a bridge or river crossing, which we call not known. For 3, all in Berwick-upon-Tweed, a way out may go through Scotland, where these flood maps stop, so that is not known either. 56 have no answer, because no mapped road is near enough or none leads on.

**That count rests on a choice of ours.** We call a walk "out" when it reaches 10 km or more of dry road that hangs together. With 3 km, 382 low risk sites have no dry way out. With 30 km it is 699, and with 100 km 977. So 698 low risk sites have an answer of their own: a dry way, but only within a patch of 10 to 100 km of dry road.
For 430 of them every way on crosses a flood zone, and for the other 268 it depends on a river crossing. Barmby on the Marsh in East Yorkshire is such a place: about 10 km of dry road, and flood zone on every road that leads away from it.
The count for one council moves too. In Runnymede 22 of 97 low risk sites have no dry way out: 19 with 3 km, and 28 with 100 km. In Somerset it is 22 of 105: 13 with 3 km, and 25 with 100 km.

For each site you get the least road in Flood Zones 2 and 3 that any way out has to cross, how much of it is in Zone 3 at least, the place where the way out first meets either zone, and how much dry road there is before that. The site's own risk level stays as it was.

Look at these before you judge a site. The 547 sites first meet a flood zone at 443 different places, so some share one: in the middle of Gloucester ten sites depend on the same street, and each has to cross about 110 m of road or more in Flood Zones 2 and 3, of which 30 m or more in Zone 3. 205 of the 547 have 50 m or less to cross in the two zones together. And 163 are on a dry area with 3 km of road
or more, which can be a whole town centre.

**The walk starts at a road, not at the site.** It takes the best mapped road at the site, or the nearest within 100 m, and does not look at the ground in between. 229 sites have a dry way out from a road at their edge while more than half of the site itself is in Flood Zone 3. The answer then says how much of the site is in the zones. If only the road nearest to the register's point counted, 547 would be 580.

**Does it find more than the site's own flood level does? Yes, but not everywhere.** We took 12,248 sites within a kilometre of a recorded river or sea flood. In 1,030 of them every road out crossed a flood that really happened. How many had each method flagged, from Flood Zone 3 alone?

| Method | Cut-off sites found | Sites flagged | Flags that a recorded flood bears out |
|---|---|---|---|
| This check of the way out | 875 (85%) | 2,619 | 33% |
| The site's own level: Zone 3 on more than a tenth of it | 779 (76%) | 2,852 | 27% |
| Any Zone 3 on the site at all (added after the first look) | 856 (83%) | 3,547 | 24% |
| Zone 3 on the ground within 100 m, no roads, as many flags | 752 (73%) | 2,619 | 29% |

- The check finds 9 more in a hundred than the site's own level (range 4 to 15).
- Of the sites in this test that the tool shows at low risk, 108 were cut off. The check had flagged 81 of them, and another 263 with no such flood on record.
- **The closest rival is a plain rule: any Zone 3 on the site at all.** The check finds 2 more in a hundred than that rule (range 4 fewer to 7 more), so it is not certain that it finds more. But the rule flags 3,547 sites to the check's 2,619.
- **In London the site's own level did as well:** 111 of 128 found, against 108. In some other places it did better: Norwich (11 of 13 found, against 4), West Lindsey (8 of 16 found, against 3), Wiltshire (5 of 5 found, against 0). Of 63 councils with five or more cut-off sites, the check found more in 33 and the site's own level in 11. These numbers are small.
- **Look at both.** The site's own level found 81 cut-off sites that the check had missed. In 69 of them the flood that cut the site off covered the site itself too.
- **On floods that did not go into the Environment Agency's flood map** the gain is smaller and not certain: 4 in a hundred (range 4 fewer to 12 more).
- **A dry answer is not a promise.** 155 sites where the check had counted no Zone 3 road on the way out were cut off all the same. And records are incomplete, so a flag without a recorded flood is not proof of a mistake.
- **A check by hand settled nothing.** We drew 60 sites and looked for what councils and site reports say about access in a flood. For 57 we found no clear statement, or could not read the document. Of the other three, the tool agrees with one. Two of the three statements do not say which size of flood they mean.
- The test uses the same roads as the check. It tests the flood maps, not whether a footpath or a private road is missing.

### Can anything say which sites will come forward?

We tried. Of the sites without permission when first listed, 30% of those listed in 2021 and 2022 got one within three years. A small model was fitted on older sites and tested on these 907. The
Brier score measures the error of a stated chance; lower is better:

| Method | Brier score |
|---|---|
| One national rate | 0.219 |
| The council's own earlier rate | 0.224 |
| Small model: size, homes, owner, flood risk, council | 0.234 |

**Not reliably.** In this test, which we set before we saw any score, one national rate did best, and the model was 7% worse (range from 50% worse to 17% better). We then tried other ways to split the sites. The model was worse for sites listed in 2021 and better for 2022, 2023 (0.154 against 0.173 for the national rate) and sites picked at random. There may be something to find, but not enough to trust for one site, so the tool gives no chance of a site coming forward. Ask the owner.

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
3. says for each site whether there is a mapped dry way out on foot, and tests that against floods that happened;
4. counts how few of the sites in real searches are on a register.

If you know of one, please open an issue and we will link to it.

## Limits

- **A first list, not a sequential test.** The council's strategic flood risk assessment comes first, then allocations, land availability assessments, permissions and sites on the market.
- **Three levels cannot rank sites within a level.** The guidance looks for the lowest risk within high risk areas too. Sites at the same level as yours are listed apart, for you to compare.
- **Some sites give no number of homes.** They are kept as candidates and counted. Check them first.
- **2,197 live entries are left out** because they lie outside the council that filed them. Nearly all are in one upload by Hackney that holds other boroughs' sites. Most of these are under the right council as well, but not all.
- **England only.** For a point in Wales, in Scotland or out at sea the tool says that the place is not covered, and lists only sites in England.
- **Registers give a point, not a boundary.** Risk is for a circle as large as the site. For a long or crooked site the true share can differ a lot.
- **The way out does not show safe access for a planning application.** That needs flood depths, speeds and a professional. It covers walking, rivers and the sea. It leaves out driving, footpaths, surface water and climate change.
- **It starts from a road at the edge of the site.** Any mapped road that the site's circle touches can be the start, and the best one counts. We do not know where the gate is, or if the ground between is dry.
- **"Out" is our own rule, 10 km of connected dry road.** The count of low risk sites without a dry way out goes from 382 to 977 if the rule is 3 km or 100 km. Our test uses the same rule for the check and for the truth, so it cannot say which size is right.
- **Bridges and raised roads are not known.** Where a road crosses a river, flooded road within 30 m (100 m for tidal rivers) is called not known. A road on a bank cannot be told from this data, so some flagged ways may be dry in fact.
- **Roads in Wales and Scotland are not checked.** These flood maps stop at the border. For 13 sites, in Berwick-upon-Tweed, Shropshire and Herefordshire, a way out over the border could make the answer better, so the tool says "not known". For these sites, look at the flood maps of [Wales](https://flood-map-for-planning.naturalresources.wales/) or [Scotland](https://beta.sepa.scot/flooding/flood-maps/) as well.
- **Short crossings are the least sure.** Roads are read in steps of about 10 m. Of the flags for up to 20 m of road, 22% were borne out by a recorded flood, and of those for more than 100 m, 39%.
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
python scripts/fetch_ways_out.py --raw <folder>
```
```bash
python scripts/england.py --raw <folder>
```
```bash
python scripts/ways_out.py --raw <folder>
```
```bash
python scripts/evaluate.py --raw <folder>
```
```bash
python scripts/recorded_floods.py --raw <folder>
```
```bash
python scripts/evaluate_ways_out.py --raw <folder>
```
```bash
python scripts/site_check.py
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

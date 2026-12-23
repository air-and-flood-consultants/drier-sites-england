# Method

## The question

New homes in an area at risk of flooding must pass a sequential test. Development should not go there "where alternative sites, appropriate for the
development, are reasonably available in areas with a lower risk of flooding" ([National Planning Policy Framework, August 2026](https://www.gov.uk/government/publications/national-planning-policy-framework--2), policy F5).
Somebody has to find those alternatives. This tool searches one source, the councils' brownfield land registers, and compares every site with the official
flood maps in the same way.

## The sites

Every council in England must publish a register of previously developed land that is suitable for homes. The national collection on planning.data.gov.uk
has the point, size, number of homes, ownership and permission of each.

- Entries with an end date have been taken off a register and are left out.
- Entries more than a kilometre outside the council that filed them are left out: 2,197 live ones. Nearly all are in one upload by Hackney that holds sites of other London
  boroughs. Of 2,080 that we checked, 1,803 have a site we kept within 50 metres, and 154 have none within 200 metres, so some real sites are missing. Councils formed in 2023 (Cumberland, North Yorkshire, Somerset, Westmorland and Furness) are checked against the districts they replaced.
- The same address at the same point is kept once, in its latest form.
- Where a size is more than 400 hectares it is read as square metres.
- The number of homes is the larger of the two figures the register gives.

## The flood risk

Two Environment Agency maps, as published: Flood Zones 2 and 3 (rivers and the sea, ignoring defences) and the risk of flooding from surface water (high, medium, low).
We read them as pictures with 10 metres to a pixel, and count how much of each site is in each class.

A register gives a point, not a boundary. So a site is taken to be a circle of its size around the point. For a long or crooked site the true share can be
quite different. Look at the site plan before you rely on it.

To compare rivers, sea and surface water, both maps go on one scale of yearly chance:

| Level | Rivers and sea | Surface water | Yearly chance |
|---|---|---|---|
| high | Flood Zone 3 | high or medium | 1 in 100 or more (1 in 200 for the sea) |
| medium | Flood Zone 2 | low | between 1 in 1,000 and 1 in 100 |
| low | none of these | none of these | less than 1 in 1,000 |

A site has a level when more than a tenth of it is there. You can change that share: homes can often stand on the dry part, and policy F5 has an
exception for sites where nothing would be built on the part at risk. The scale is ours, not the government's. A council may rank differently.

## The search

You choose the area of search, because the policy ties it to the catchment of the development, and the guidance says that for fewer than ten homes it would not usually go beyond the town, or
the village and its immediate neighbours. A site is a candidate if its level is lower than the proposal's and the register does not say it is too small. Where the
register gives no number of homes the site is kept, and the answer says how many are like that. Sites that fail only on size are added up, because the guidance allows ["a series of two or more smaller
sites"](https://www.gov.uk/guidance/flood-risk-and-coastal-change) (paragraph 028). Every site that is ruled out has its reason.

Sites at the same level as the proposal are listed apart, not ruled out. The guidance (paragraph 024) goes on to look for the lowest risk sites within medium and then high risk areas. Three levels cannot do that, so the user
has to compare them, with depth, speed and hazard from the council's flood risk assessment.

A postcode is read as the middle of its sector. Half of English postcodes are within 0.7 km of that point and nine in ten within 3 km.

The tool never says that a site is reasonably available. That also depends on whether it is suitable and whether it could be developed at the same time as the proposal, and the
council decides.

## Tests

Written down before any score was seen, except where it says "added after".

1. **Can anything say which sites come forward?** Sites without permission when first listed: did they get one within three years? Fitted on sites listed up to the
   end of 2017, tested on those listed in 2021 and 2022. Sites marked as permitted without a date are left out, because we cannot tell when. Two kinds of
   small model (a logistic regression and boosted trees) were compared by cross-validation on the older sites, and the better one was tested once, against one national rate and the
   council's own earlier rate. Score: the Brier score. Range: councils resampled.
   The scores were worked out again after two corrections to the data, whole circles at the edges of the map squares and seven sites with a position in the sea or in Wales. The method and the split did not change, and nor did the order of the three.

   Added after that test was seen, in a check before publication: the same three methods on other splits. In the three splits by year, the sites used for fitting had their three years before the test year began. The random split has no such order, so it is the easiest of the four.

   | Test sites | Sites | National rate | Council's rate | Small model |
   |---|---|---|---|---|
   | Listed in 2021 | 551 | 0.209 | 0.212 | 0.229 |
   | Listed in 2022 | 356 | 0.233 | 0.236 | 0.230 |
   | Listed in 2023 | 318 | 0.173 | 0.166 | 0.154 |
   | A fifth at random, five times | 12,021 | 0.178 | 0.160 | 0.152 |

   The model is ahead in three of the four. So the first test does not prove that nothing can be learned, and these do not prove that it can: we chose to look at them afterwards.
2. **Are the sites that real reports consider on a register?** A helper collected 12 published sequential tests, officers' reports and appeal decisions from 12
   councils, 2022 to 2026, without seeing this tool. Five of them name every site they discuss, and only those are counted. The Yatton appeal decision (North Somerset) lists the 36 sites the two sides disagreed on, not the whole search. Addresses were compared by a script
   and every likely match was then checked by eye. Two matches in Stockport are doubtful and are counted as matches. `results/reports.csv` has the counts and a link to each document. `results/report_matches.csv` has the matches. Five documents are few, and they are not a random sample.
   An earlier count also used documents that name only some of their sites. A check before publication showed that this says nothing about the rest, so those are out.

We do not say what those reports missed. Each one had its own rules, such as a smallest size, and a site on a register may have been left out for a good reason.

## What it does not know

- Flood defences. Flood Zones show the land that would flood without them, which is also how the sequential test uses them. Land behind good defences, as along the Thames, counts as high risk here.
- Groundwater, sewers, reservoirs and historic floods.
- Climate change. The Environment Agency publishes maps for the future as well. Use them, and the council's strategic flood risk assessment, for the real test.
- Whether a site is still for sale, already built, or tied up. Some entries have not been updated for years.
- Greenfield sites, and most small permissions and sites on the market.

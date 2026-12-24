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

A point in Wales, in Scotland or out at sea is answered with a warning, because the registers and flood maps cover England only. A circle around it can still reach sites in England. The outline used for this is drawn 300 m wide of the coast and the border, so within a few hundred metres of the edge a point may count as England.

The tool never says that a site is reasonably available. That also depends on whether it is suitable and whether it could be developed at the same time as the proposal, and the
council decides.

## The way out

The question is whether a person can walk from the site to the main dry road network without crossing a mapped flood zone.

1. **Roads.** OS Open Roads without motorways and guided busways, within 5 km of a site or more. Every road is cut into steps of about 10 m, and each step takes the class of the 10 m map pixel under its middle: dry, Flood Zone 2 or Flood Zone 3. These flood maps stop at the border, so roads in Wales and Scotland have no class. Everything is worked out twice: on the roads in England alone, and with the roads over the border as if they were all dry. Where the second gives a better answer, the tool says "not known". That is so for 13 sites, 3 of them at low risk. Everywhere else the answer holds whatever those roads are like, and the metres are the least of the two. About 1,800 km of road in England is in map squares that we did not fetch, because no site is within 5 km, most of it around Skegness. We put it back as if it were dry, area by area, for all sites within about 25 km. No answer changed.
2. **River crossings.** Where a road crosses a line in OS Open Rivers, flooded steps within 30 m of the crossing are "not known", and within 100 m for tidal rivers. So are road tunnels. We never call them dry or flooded. A road raised on a bank cannot be told from this data.
3. **Out.** Connected pieces of dry road with 10 km or more in total are the main dry network. A smaller piece is an island. The size is our own choice, made before the test. The answers depend on it, and the test cannot say which size is right, because it uses the same size for the check and for the truth:

   | "Out" means dry road of | Low risk sites with no dry way out | Not known, a crossing | Answers that change, all sites |
   |---|---|---|---|
   | 3 km | 382 | 23 | 398 |
   | 10 km (used) | 547 | 54 | |
   | 30 km | 699 | 125 | 391 |
   | 100 km | 977 | 319 | 1141 |

   So a dry way that stays within a patch of 10 to 100 km of dry road has an answer of its own, with the size of the patch and the least road in Flood Zones 2 and 3 on the way to a larger network. 1,100 sites have it, 698 of them at low risk. 369 are on patches of less than 30 km. For 681 of the 1,100 every way on crosses a flood zone, and for 419 it depends on a river crossing.
4. **Start.** Every road that the site's circle touches, and the best of them counts. If there is none, the nearest road within 100 m of the circle. If there is none, the tool gives no answer. We do not know where a site's gate is, and the ground between the site and the road is not looked at. Of the 23,023 sites with a dry way out or a dry patch, 1,323 are themselves in Zone 2 or 3 on more than a tenth, 229 are in Zone 3 on more than half, and 29 on 90% or more. The answer says so. If only the road nearest to the register's point counted, 719 answers would change, and 547 would be 580.
5. **The best way** is the one with the fewest metres of flooded road, then the fewest metres at river crossings, then the shortest. It is worked out twice: for Zone 3 alone, and for Zones 2 and 3 together. The tool gives the metres of both. Each is the least that any way out has to cross. The place, the crossings and the dry road before the place are for Zones 2 and 3 together. The place is the first step of the way that is in a zone, on a river crossing or not.

The tool also gives the length of dry road that can be reached before the water. Of the 547 sites at low risk without a dry way out, 112 have less than 100 m of dry road before the first flood zone, 163 are on an area with 3 km of dry road or more, and the middle value is 1.0 km. They first meet a flood zone at 443 different places. 117 have 20 m or less to cross in the two zones together, which is one or two steps of road and the least sure.

The answers: a dry way out is mapped; a dry way, but only within a patch; crosses Zone 2; crosses Zone 3; not known, because it depends on a crossing; not known, because a way out may go through Wales or Scotland; no answer.

**Changed in review, after the test.** The first version gave the place, the crossings and the dry road before them for Zone 3 alone where the way crossed Zone 3, so some "dry" road was in Zone 2. It called 49 sites, 11 of them at low risk, "not known" because of a bridge, although they have to cross Zone 2 road whatever the bridge does. They now count as crossing Zone 2, which took the count of low risk sites without a dry way out from 536 to 547. And it called a dry patch simply dry. None of this changes what the check flags in test 3, which uses the metres in Zone 3. Later the border rule in step 1 came in. It took 10 sites out of test 3, none of them cut off by a recorded flood or flagged by the check, so what the check found and flagged stayed the same.

Surface water is not in the way out. We tested it, and by the rule set beforehand it stays out: see test 3.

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

3. **Does the way out check find sites that a flood really cut off?** The Environment Agency's Recorded Flood Outlines, 31,782 of them, were kept for this. 4,389 are left out, because their source is not known or is groundwater, which neither map covers. One flood is all outlines of one kind that start within three days of the first. An outline dated 1 January stands for "that year" and is only joined to those filed under the same record. A site within a kilometre of an outline is scored. It was cut off if every way out along the same roads crosses the flood. 34 sites where it touched the way only at a river crossing are left out. So are 10 near the border whose way out is not known.

   **Flood Zone 2 holds the recorded floods that the Environment Agency accepted for it, 17,795 outlines, so it would be marked with its own answers.** The main test therefore uses Zone 3 alone, for the check and for its rivals. Range: squares of 20 km drawn again.

   | River and sea floods | Sites | Cut off | Way out check | Site's own level | Ground around, as many flags |
   |---|---|---|---|---|---|
   | All, Zone 3 alone | 12,248 | 1,030 | 85% | 76% | 73% |
   | The site itself outside that flood | 11,572 | 354 | 91% | 64% | 68% |
   | At least 50 m of flooded road | 12,248 | 786 | 87% | 76% | 76% |
   | Only floods that are not in Zone 2, Zone 3 alone | 7,956 | 546 | 82% | 77% | 74% |
   | The same floods, Zones 2 and 3 | 7,956 | 546 | 86% | 85% | 84% |
   | Marked with its own answers: all floods, Zones 2 and 3 | 12,248 | 1,030 | 93% | 86% | 85% |

   "Ground around" is the share of land in the flood zone within 100, 250 or 500 m, without any roads, with as many sites flagged as the check flags. The best of the three distances is shown, which favours it. The check beats the site's own level by 9 points (range 4 to 15) in the first row, by 4 (range -4 to 12) in the fourth and by 2 (range -4 to 8) in the fifth. So on floods that the map has not seen, the gain is not certain. In London the site's own level found 111 of 128 and the check 108. It was also ahead in Norwich (11 of 13 found, against 4), West Lindsey (8 of 16 found, against 3), Wiltshire (5 of 5 found, against 0). Of the 63 councils with five cut-off sites or more, the check found more in 33, the site's own level in 11, and the others are level. Over all sites, the own level found 81 that the check had missed. In 69 of them the flood that cut the site off covered the site itself too. 33 of the 81 are answered dry or dry patch today, with the share of the site in the zones beside it.

   False flags: the check flagged 15.5% of the sites that no recorded flood cut off, and the site's own level 18.5%. Records are incomplete, so these are upper limits.

   Added after the first look: the rival "any Zone 3 on the site" (83% found, 3,547 flagged; the check finds 2 points more, range -4 to 7), river crossings in Zone 3 counted as flooded (86% found, 2,734 flagged), and the main dry network of 3 km (82%, 2,403), 30 km (85%, 2,757) and 100 km (86%, 2,966). No setting was changed after the test.

   The test shares its roads and its starting points with the check, which favours the check over the rivals. It says nothing about footpaths or roads missing from the map.

   **Surface water.** The rule was: it goes in only if it finds more cut-off sites than the site's own surface water level and flags no more sites. On floods recorded as surface water it found 17 of 35, against 7, but flagged 739 sites against 588. So it stays out. 35 sites are few.

4. **What do published documents say about 60 of these sites?** Drawn at random from sites with 20 homes or more: when they were drawn, the tool said for 30 that the way out crosses a flood zone, and for the other 30 that there is a dry way out although a flood zone touches the site. Since the changes made in review it is 29 and 29, one dry patch and one not known at the border. The three clear cases below have the same answers as before. Two helpers, AI programs that were given the list without the tool's answers, looked for a statement on access or escape in council flood assessments, site reports and committee papers. For 57 sites the result is unclear: nothing was found, the document could not be read, or it does not speak about access. In the three with a statement the tool agrees once. In Chelmsford the council's assessment and the tool both say dry for today's 1 in 100 flood, but the assessment counts defences and says access is severely impacted with climate change. In Dover a 2010 report says there is no dry access in extreme floods, and that some street fronts have safe access; the tool says dry. In York a report says there are safe routes; the tool finds 20 m of road in Flood Zone 3. We read these three passages ourselves. Three cases cannot show how good the tool is. `results/site_check.csv` has all 60.

We do not say what those reports missed. Each one had its own rules, such as a smallest size, and a site on a register may have been left out for a good reason.

## What it does not know

- Flood defences. Flood Zones show the land that would flood without them, which is also how the sequential test uses them. Land behind good defences, as along the Thames, counts as high risk here.
- Groundwater, sewers, reservoirs and historic floods.
- Climate change. The Environment Agency publishes maps for the future as well. Use them, and the council's strategic flood risk assessment, for the real test.
- Whether a site is still for sale, already built, or tied up. Some entries have not been updated for years.
- Greenfield sites, and most small permissions and sites on the market.

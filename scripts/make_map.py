"""Write docs/index.html, the map page.

    python scripts/make_map.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from drier_sites import tables  # noqa: E402
from drier_sites.tool import OUTSIDE, WAY_NOTE, WAYS, level, row_note  # noqa: E402
from page import bars, legend, render, table  # noqa: E402

COLOURS = ["#cce3fd", "#338ced", "#0e3d7e"]  # low, medium, high
WAY_COLOURS = ["#cce3fd", "#efc03c", "#b07fd8", "#5b1a8b", "#8a8f96", "#8a8f96", "#ffffff"]  # in the order of WAYS; the two kinds of "not known" look the same
EXAMPLE = "Stockport Metropolitan Borough Council"


def way(r):
    """The way out for the page: a number for the answer, and only where it is not dry the metres, the place and the road. For a patch: its size and what lies beyond it."""
    k = list(WAYS).index(r.way_out)
    if r.way_out == "dry patch":
        return [k, 0, 0, 0, 0, 0, "", r.dry_road_km, int(r.beyond_m), int(r.beyond_crossing_m)]
    if pd.isna(r.meets_lat):
        return [k]
    return [k, int(r.zone3_m), int(r.zones_m), int(r.crossing_m), r.meets_lat, r.meets_lon, r.meets_road if isinstance(r.meets_road, str) else "", r.dry_road_km]


def main():
    d, about = tables.sites(), tables.about()
    names = sorted(d.council.unique())
    num = {n: i for i, n in enumerate(names)}
    blank = lambda v: 0 if pd.isna(v) else v  # noqa: E731
    rows = [
        [r.lat, r.lon, int(blank(r.homes)), round(float(blank(r.hectares)), 2), int(r.permitted), *[round(float(v), 3) for v in (r.high, r.medium)], num[r.council], r.address if isinstance(r.address, str) else "",
         r.permission_date if isinstance(r.permission_date, str) else "", *[round(100 * float(v)) for v in (r.zone3, r.zone2, r.surface_high, r.surface_medium, r.surface_low)], r.reference if isinstance(r.reference, str) else "", *way(r)]
        for r in d.itertuples()
    ]
    lv = level(d.high, d.medium)
    s = tables.sectors()
    short = [n.replace("Metropolitan Borough Council", "").replace("London Borough of ", "").replace("Borough Council", "").replace("District Council", "").replace("City Council", "").replace(" Council", "").replace("Royal Borough of ", "").replace(" Metropolitan", "").strip() for n in names]
    js = (ROOT / "scripts/search.js").read_text().split("if (typeof module")[0] + """
const COL=%s,WCOL=%s,$=i=>document.getElementById(i),S=DATA.sites,esc=t=>String(t).replace(/[<&>"]/g,c=>({'<':'&lt;','&':'&amp;','>':'&gt;','"':'&quot;'}[c]));
const homesText=s=>s[2]?s[2].toLocaleString('en-GB'):'not given';
const some=l=>l.filter(x=>x[1]>0).map(x=>x[0]+' '+x[1]+'%%').join(', '),parts=s=>{const a=some([['zone 3',s[10]],['zone 2',s[11]]]),b=some([['high',s[12]],['medium',s[13]],['low',s[14]]]);return [a,b&&'surface water '+b].filter(Boolean).join('; ')||'none mapped'};
const old=s=>s[9]&&s[9]<DATA.old,perm=s=>s[4]?(s[9]?s[9].slice(0,7)+(old(s)?', lapsed or begun?':''):'yes, no date'):'not recorded';
const PATCH=1,BORDER=5,NONE=6,ten=v=>Math.max(10,Math.floor(v/10+.5)*10).toLocaleString('en-GB')+' m';
const metres=(b,z,c)=>[b?'about '+ten(b)+' or more of road in Flood Zones 2 and 3'+(z?', of which '+ten(z)+' or more in Zone 3':''):'',c?'about '+ten(c)+' at a river crossing, not known':''].filter(Boolean).join(', ');
const answer=s=>DATA.ways[s[16]]+(s[10]+s[11]>+$('limit').value?'; '+[[s[10],3],[s[11],2]].filter(x=>x[0]).map(x=>x[0]+'%% in Flood Zone '+x[1]).join(' and ').replace('%% in','%% of the site itself is in'):'');
const deg=v=>v&&Math.abs(v)<1e-4?v.toExponential().replace(/-(\\d)$/,'-0$1'):String(v); // as the command line writes it: 2e-05
const wayText=s=>{if(s[16]===PATCH)return answer(s)+' (here '+s[23].toFixed(1)+' km; to go further: '+metres(s[24],0,s[25])+')';const m=metres(s[18],s[17],s[19]);return answer(s)+(m?' ('+m+')':'')+(s[20]?', first met at '+deg(s[20])+', '+deg(s[21])+(s[22]?' ('+s[22]+')':'')+(s[23]?', after an area with '+s[23].toFixed(1)+' km of dry road':', with less than 100 m of dry road before it'):'')};
const wayCount=l=>DATA.ways.map((w,k)=>[l.filter(x=>S[x.i][16]===k).length,w]).filter(x=>x[0]).map(x=>x[0]+(x[0]===1?' site: ':' sites: ')+esc(x[1])).join('; ');
let spot=null;const meet=s=>{if(spot){spot.remove();spot=null}if(s[20])spot=L.circleMarker([s[20],s[21]],{radius:8,color:'#c2185b',weight:3,fill:false}).bindTooltip('The way out first meets Flood Zone 2 or 3, or a river crossing, here').addTo(map)};
const dots=S.map(s=>L.circleMarker([s[0],s[1]],{radius:2.4,stroke:false,fillColor:COL[level(s,.1)],fillOpacity:.95}).bindTooltip(()=>tip({'Site':s[8]||'no address','Council':DATA.councils[s[7]],'Homes':homesText(s),'Permission':perm(s),'Share of the site at risk':parts(s),'Way out on foot':wayText(s)})).on('click',()=>meet(s)).addTo(map));
let ring=null,last=null,area=null;
const size=()=>{const z=map.getZoom();return z<8?2.4:z<10?3.5:z<12?5:7};
function paint(){document.querySelectorAll('.ringed').forEach(e=>e.textContent='in your search, at '+($('own').value==='medium'?'low flood risk':'lower flood risk than your site'));$('lrisk').hidden=$('show').value==='way';$('lway').hidden=!$('lrisk').hidden;const on=last?new Set(last.good.map(x=>x.i)):null,all=last?new Set([...last.good,...last.same,...last.out].map(x=>x.i)):null,limit=+$('limit').value/100;
 dots.forEach((m,i)=>{const o=on&&on.has(i),a=!all||all.has(i);m.setRadius(size()*(o?1.5:1));const w=$('show').value==='way';m.setStyle({fillColor:w?WCOL[S[i][16]]:COL[level(S[i],limit)],fillOpacity:a?.95:.25,stroke:!!o||(w&&S[i][16]===NONE),color:o?'#f47230':'#8a8f96',weight:o?2.5:1})});if(last)last.good.forEach(x=>dots[x.i].bringToFront())}
map.on('zoomend',paint);
const place=t=>{t=t.trim();let m=t.match(/^(-?\\d+(?:\\.\\d+)?)\\s*[, ]\\s*(-?\\d+(?:\\.\\d+)?)$/);if(m)return[+m[1],+m[2]];if(/^[A-Z]{1,2}\\d[A-Z\\d]?$/i.test(t))return null;m=t.toUpperCase().match(/^([A-Z]{1,2}\\d[A-Z\\d]?)\\s*(\\d)([A-Z]{2})?$/);return m&&DATA.sectors[m[1]+' '+m[2]]||null};
const inEngland=(a,o)=>DATA.england.reduce((n,r)=>{for(let i=1;i<r.length;i++){const p=r[i-1],q=r[i];if((p[0]>a)!==(q[0]>a)&&o<p[1]+(a-p[0])*(q[1]-p[1])/(q[0]-p[0]))n=!n}return n},false);
let abroad='';
function run(){abroad='';
 const homes=Math.max(1,+$('homes').value||1),own=$('own').value==='high'?2:1,limit=+$('limit').value/100,km=+$('km').value||5;let where;
 if(ring){ring.remove();ring=null}
 if($('place').value.trim()){const p=place($('place').value);if(!p){$('out').textContent='Give a whole English postcode, or a latitude and longitude.';$('list').innerHTML='';last=null;paint();return}
  if(!inEngland(p[0],p[1]))abroad=DATA.outside;where={lat:p[0],lon:p[1],km};ring=L.circle(p,{radius:km*1000,color:'#191919',weight:1.5,fill:false,interactive:false}).addTo(map);map.fitBounds(ring.getBounds());area='within '+km+' km of '+$('place').value.trim().toUpperCase()}
 else if($('go').value!==''){const c=+$('go').value;where={council:c};area='on the register of '+DATA.councils[c];map.fitBounds(L.latLngBounds(S.filter(s=>s[7]===c).map(s=>[s[0],s[1]])).pad(.05))}
 else{last=null;area=null;$('out').innerHTML='Choose a council, or give a postcode and a distance.';$('list').innerHTML='';map.setView([52.9,-1.4],6);paint();return}
 last=search(S,where,homes,own,limit);const n=last.good.length+last.same.length+last.out.length,blank=last.good.filter(x=>!S[x.i][2]).length,near=ring&&!/^-?\\d/.test($('place').value.trim()),no=last.good.filter(x=>!S[x.i][4]).length,ol=last.good.filter(x=>S[x.i][4]&&old(S[x.i])).length;
 const risk=own===2?'high':'medium',g=last.good.length;$('out').innerHTML=(abroad?`<p><b>${esc(abroad)}</b></p>`:'')+(!n?`<p><b>No register sites</b> ${esc(area)}.</p>`:!g?`<p><b>None of the ${n} register sites</b> ${esc(area)} is at lower mapped flood risk than a site at ${risk} risk${homes>1?` with room for ${homes} homes`:''}.</p>`:`<p><b>${g} of ${n} register sites</b> ${esc(area)} ${g>1?'are':'is'} at lower mapped flood risk than a site at ${risk} risk${homes>1?`: ${g-blank} with room for ${homes} homes or more, and ${blank} where the register gives no number of homes`:''}.</p><p>No permission recorded: ${no}. Permission more than three years old, so probably lapsed or the work has begun: ${ol}.</p><p>Way out of these sites on foot, for flooding from rivers and the sea: ${wayCount(last.good)}.</p>`)+(last.small.length?`<p>Another ${last.small.length} lower-risk sites are smaller. Together they have ${last.small.reduce((a,i)=>a+S[i][2],0).toLocaleString('en-GB')} homes on the register. The guidance allows a series of smaller sites.</p>`:'')+(last.same.length?`<p>${last.same.length} more at ${risk} risk like yours. If nothing at lower risk is available, the guidance says to look for the lowest risk among those too. Compare them by hand: they are in the download.</p>`:'')+(near?'<p>The circle starts from the middle of the postcode sector. For an exact start, give a latitude and longitude.</p>':'');
 $('list').innerHTML=last.good.length?`<table><thead><tr><th>Site</th>${last.good[0].km===null?'':'<th>km</th>'}<th>Risk</th><th class="say">Way out on foot</th><th>Homes</th><th>Hectares</th><th>Permission</th><th class="say">Share at risk</th></tr></thead><tbody>${last.good.slice(0,200).map(x=>{const s=S[x.i];return `<tr data-i="${x.i}"><td>${esc(s[8]||'no address')}</td>${x.km===null?'':`<td>${x.km.toFixed(1)}</td>`}<td>${LEVELS[x.level]}</td><td class="say way">${esc(wayText(s))}</td><td>${homesText(s)}</td><td>${s[3]||'not given'}</td><td>${perm(s)}</td><td class="say">${esc(parts(s))}</td></tr>`}).join('')}</tbody></table>`:'';
 $('list').querySelectorAll('tr[data-i]').forEach(r=>r.addEventListener('click',()=>{const s=S[r.dataset.i];map.setView([s[0],s[1]],15);meet(s);dots[r.dataset.i].openTooltip()}));paint()}
$('csv').addEventListener('click',()=>{if(!last)return;const q=v=>{let t=String(v??'');if(/^[=+@-]/.test(t)&&isNaN(t))t="'"+t;return '"'+t.replace(/"/g,'""')+'"'};
 const rows=[['result','reasons','address','council','register reference','km','homes','hectares','permission','permission date','mapped flood risk','flood zone 3 %%','flood zone 2 %%','surface high %%','surface medium %%','surface low %%','latitude','longitude','way out on foot','way out: least road in zones 2 and 3, m','way out: least road in zone 3, m','way out: not known at river crossings, m','way out first meets: latitude','way out first meets: longitude','way out first meets: road','way out: dry road before that, km','way out: dry patch, km','way out: road in zones 2 and 3 beyond the patch, m','way out: not known at river crossings beyond the patch, m','note']];const note=(abroad?abroad+' ':'')+DATA.note.replace('10%%',$('limit').value+'%%');
 for(const [name,l] of [['candidate',last.good],['same level: compare',last.same],['ruled out',last.out]])for(const x of l){const s=S[x.i];rows.push([name,x.why,s[8],DATA.councils[s[7]],s[15],x.km===null?'':x.km.toFixed(2),s[2]||'',s[3]||'',s[4]?'yes':'not recorded',s[9],LEVELS[x.level],s[10],s[11],s[12],s[13],s[14],s[0],s[1],answer(s),...(s[16]>=BORDER?['','','']:[s[18]||0,s[17]||0,s[19]||0]),s[20]||'',s[21]||'',s[22]||'',...(s[16]===PATCH?['',s[23],s[24],s[25]]:[s[23]??'','','','']),note])}
 if(rows.length===1)rows.push(['no register sites in the area of search',...Array(28).fill(''),note]);
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+rows.map(r=>r.map(q).join(',')).join('\\r\\n')],{type:'text/csv'}));a.download='register-sites.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
if(map.getSize().x>700){const c=L.control({position:'topleft'});c.onAdd=()=>{const b=L.DomUtil.create('div','inmap');b.appendChild($('lway'));return b};c.addTo(map)}
$('go').addEventListener('change',()=>{$('place').value='';run()});$('place').addEventListener('change',()=>{if($('place').value.trim())$('go').value=''});['place','km','homes','own','limit'].forEach(i=>$(i).addEventListener('change',run));$('show').addEventListener('change',paint);run();
""" % (json.dumps(COLOURS), json.dumps(WAY_COLOURS))
    order = sorted(range(len(names)), key=lambda i: short[i])
    opts = '<option value="">All of England</option>' + "".join(f'<option value="{i}"{" selected" if names[i] == EXAMPLE else ""}>{short[i]}</option>' for i in order)
    t = d.assign(level=lv, homes=d.homes.fillna(0)).groupby("council").agg(sites=("level", "size"), low=("level", lambda v: (v == 0).mean()), high=("level", lambda v: (v == 2).mean()), free=("level", lambda v: ((v == 0) & (d.permitted[v.index] == 0)).sum()))
    t = t[t.sites >= 20].sort_values("high", ascending=False)
    a = about["reports"]
    free = int(((lv == 0) & (d.permitted == 0)).sum())
    ways = json.loads((ROOT / "results/metrics.json").read_text())["ways_out"]
    reg, test = ways["register"]["by_answer_at_low_risk"], ways["test"]["rivers"]
    every, later = test["all"], test["added_after_the_first_look"]
    stuck = reg["crosses zone 3"] + reg["crosses zone 2"]
    found = bars([(f"{name} ({x['flagged']:,} sites flagged)", x["found_share"], k > 0) for k, (name, x) in enumerate((
        ("this check of the way out", every["check"]), ("any Flood Zone 3 on the site at all", later["any_zone_3_on_the_site"]),
        ("the site's own level: Flood Zone 3 on more than a tenth of it", every["own_level"]), ("the ground within 100 m, without roads", every["ground_100_m"])))])
    sizes, patch, drawn = ways["other_sizes_of_dry_network"], ways["dry_patches"]["at_low_risk"], ways["low_risk_without_a_dry_way"]
    body = f"""<style>.ctl{{display:flex;flex-wrap:wrap;gap:12px 16px;margin:0 0 12px;align-items:end}}.ctl label{{font-size:14px;color:var(--ink2);display:grid;grid-template-columns:minmax(0,1fr);gap:4px;max-width:100%;min-width:0}}
input,select,button{{font:inherit;font-size:15px;padding:7px 9px;border:1px solid #b9bec5;border-radius:6px;background:#fff;color:var(--ink);max-width:100%}}button{{cursor:pointer}}input[type=number]{{width:100px}}
.scroll{{max-height:420px;overflow:auto}}#list{{max-height:420px;overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:8px}}#list:empty{{display:none}}#list td:first-child{{white-space:normal;min-width:220px}}#list .say{{white-space:normal;min-width:170px;text-align:left}}#list .way{{min-width:380px}}@media(max-width:600px){{#list .way{{min-width:240px}}}}#list tbody tr{{cursor:pointer}}#out p{{margin:6px 0 10px}}.inmap .legend{{display:grid;gap:4px;margin:0;padding:8px 10px;background:#fff;border:1px solid var(--line);border-radius:6px;font-size:13px;color:var(--ink)}}.leaflet-tooltip{{white-space:normal;width:max-content;max-width:min(320px,40vw)}}@media(max-width:600px){{.leaflet-tooltip{{max-width:42vw;font-size:11px;line-height:1.25}}}}</style>
<h2>Sites to check</h2><p class="lede"><b>Candidates to check, not sites found to be reasonably available.</b> The council decides that. Registers leave out most possible sites, so a short or empty list does not show that there is no drier one.</p><div id="out" aria-live="polite"></div><div id="list"></div><p><button id="csv" type="button">Download every site looked at, with the reasons (CSV)</button></p>
<h2>Is there a dry way out?</h2><p class="lede">A dry home is little use in a flood if every road from it is under water. National guidance asks for <a href="https://www.gov.uk/guidance/flood-risk-and-coastal-change">access routes that people can use safely in the flood the site is designed for</a>. So for each site we looked for a walk along mapped roads that stays out of Flood Zones 2 and 3, the areas that rivers and the sea could flood if there were no defences. Of the {ways['register']['low_risk_sites']:,} sites at low risk, {stuck} have no such way: {reg['crosses zone 3']} have to cross Flood Zone 3, and {reg['crosses zone 2']} can keep out of mapped Zone 3 road but not out of Zone 2. Another {reg['bridge']} depend on a bridge or river crossing, which we call not known. The {stuck} sites first meet a flood zone at {drawn['places_first_met']} different places, and {drawn['island_of_3_km_or_more']} are on a dry area with 3 km of road or more, which can be a whole town centre.</p>
<p class="lede"><b>The count depends on what we call out: 10 km or more of dry road that hangs together.</b> That is our own choice. With 3 km, {sizes['3 km']['low_risk_without_a_dry_way']} sites have no dry way out, and with 100 km {sizes['100 km']['low_risk_without_a_dry_way']}. So {patch['sites']} low risk sites have an answer of their own: their dry way stays within a patch of 10 to 100 km of dry road, and every way on crosses a flood zone or a river crossing. The walk starts at the best mapped road at the site, or the nearest within 100 m. The ground between the site and that road is not looked at.</p><p class="lede"> Choose "way out on foot" above the list to see them, and click a site to see where its way out first meets a flood zone. This does not change the site's own risk level.</p>
<p class="lede"><b>It does not show safe access for a planning application.</b> That needs flood depths, speeds and a professional. Surface water, footpaths and driving are left out. Raised roads cannot be told from this data. Roads in Wales and Scotland are not checked, because these flood maps stop at the border: for {ways['register']['by_answer']['border']} sites a way out may go over it, so their answer is not known.</p>
<h2>How good is the way out check?</h2><p class="lede">Tested on {every['cut_off']:,} sites where a recorded river or sea flood covered every mapped road out. Share of them that each method had flagged, from Flood Zone 3 alone:</p>{found}
<p class="lede" style="margin-top:12px">The check flagged {every['check']['flagged']:,} sites and the site's own level {every['own_level']['flagged']:,}. Most flags are not borne out by a recorded flood: {every['check']['right_when_flagged']:.0%} of the check's are. Records are incomplete, and a dry answer is not a promise: {later['by_metres']['no crossing']['cut_off']} sites where it had counted no Zone 3 road on the way out were cut off all the same. The rule "any Flood Zone 3 on the site at all" comes close to the check, but flags far more sites. In London the site's own level did as well as the check, and in some other places it did better.</p>
<h2>What the registers leave out</h2><p class="lede">Registers hold previously developed land only: no greenfield sites, and few small permissions or sites for sale. We read {a['reports']} published documents on sequential tests that name every site they discuss. Of {a['sites']} entries, {a['on_register']} were on a register.</p>
<h2>How the risk is judged</h2><p class="lede">One scale for rivers, sea and surface water, by yearly chance. The scale is ours, not the government's, and a council may rank differently. High: Flood Zone 3, or surface water high or medium, about 1 in 100 a year or more (1 in 200 for the sea). Medium: Flood Zone 2, or surface water low, between 1 in 1,000 and 1 in 100. Low: none of these on more than the share of the site you allow. Flood Zones ignore flood defences, and so does the sequential test: land behind the Thames defences counts as high. Registers give a point, not a boundary, so the risk is for a circle as large as the site.</p>
<h2>By council</h2><p class="lede">Councils with 20 or more sites on the register. Click a heading to sort.</p><div class="scroll">{table(["Council", "Sites", "High risk", "Low risk", "Low risk, no permission recorded"], [[n, f"{int(r.sites):,}", f"{r.high:.0%}", f"{r.low:.0%}", f"{int(r.free):,}"] for n, r in t.iterrows()])}</div>"""
    page = render(
        title="Is there a drier site for these homes?",
        lede=f"In a flood risk area, new homes need a sequential test: is there a reasonably available site with lower flood risk? This map starts that search. It checks {len(d):,} sites on England's brownfield land registers against the official flood maps.",
        tiles=[
            (f"{len(d):,}", f"sites on the registers of {len(names)} councils, each checked for rivers, sea and surface water"),
            (f"{(lv == 2).mean():.0%}", "are at high mapped risk from at least one of them on more than a tenth of the site"),
            (f"{free:,}", "are at low mapped risk and have no permission recorded"),
            (f"{stuck}", f"of the {ways['register']['low_risk_sites']:,} at low risk have no mapped way out on foot that stays outside the river and sea flood zones (out: 10 km or more of dry road)"),
        ],
        data={"note": row_note(), "outside": OUTSIDE, "england": [r.tolist() for r in tables.england()],"ways": list(WAYS.values()), "old": about["old_permission_before"], "sites": rows, "councils": short, "sectors": {k: [a_, b_] for k, a_, b_ in zip(s.index, s.lat, s.lon)}},
        map_js=js,
        legend_html=f"""<div class="ctl" style="margin:12px 0 0"><label>Council<select id="go">{opts}</select></label><label>or a postcode<input id="place" size="12" placeholder="SK7 1AB"></label><label>within, km<input id="km" type="number" min="0.5" max="60" step="0.5" value="5"></label>
<label>Homes needed<input id="homes" type="number" min="1" value="10"></label><label>Risk at your own site<select id="own"><option value="high">high</option><option value="medium">medium</option></select></label><label>Share of a site that may be at risk<select id="limit"><option value="0">none</option><option value="10" selected>up to 10%</option><option value="25">up to 25%</option></select></label><label>Colour the sites by<select id="show"><option value="risk">flood risk of the site</option><option value="way">way out on foot</option></select></label></div>"""
        + "".join(f'<div id="{i}"{h}>' + legend(list(zip(c, words))).replace('<div class="legend">', f'<div class="legend">{head}').replace("</div>", f'{more}<span><i class="dot" style="border-color:#f47230"></i><span class="ringed">in your search, at lower flood risk than your site</span></span></div>') + "</div>" for i, h, c, words, more, head in (
            ("lrisk", "", COLOURS, ["low mapped risk", "medium", "high"], "", ""),
            ("lway", " hidden", WAY_COLOURS[:5], ["a dry way out on foot is mapped", "dry, but only within a patch of 10 to 100 km of road", "has to cross Flood Zone 2", "has to cross Flood Zone 3", "not known: a river crossing, or a way over the border"], '<span><i class="dot" style="border-color:#8a8f96"></i>no answer: no mapped road near</span>', "<b>Way out on foot. Rivers and sea only, defences ignored</b>"))),
        body=body,
        footer=f"A first look from open data, not a sequential test and not planning advice. The council's strategic flood risk assessment comes first. Groundwater, sewers, reservoirs and climate change are not covered. Registers as published on planning.data.gov.uk, {about['register_nice']}. "
        "Registers &copy; Crown copyright and database right 2026. Contains Environment Agency information &copy; Environment Agency copyright and/or database right 2026. Some features of the flood maps are based on digital spatial data from the Centre for Ecology &amp; Hydrology, &copy; NERC (CEH). Roads and rivers: contains OS data &copy; Crown copyright and database right 2026. Postcodes: Royal Mail data &copy; Royal Mail copyright and database right 2026 and National Statistics data &copy; Crown copyright and database right 2026. "
        "Outline of England: Source: Office for National Statistics licensed under the Open Government Licence v3.0. "
        "All under the Open Government Licence v3.0. Your search stays in this browser. Built by Air &amp; Flood Consultants. Code: Apache 2.0.",
        centre=(52.9, -1.4), zoom=6,
    )
    (ROOT / "docs/index.html").write_text(page)
    print(f"docs/index.html {len(page) / 1e6:.1f} MB; levels {np.bincount(lv) / len(lv)}")


if __name__ == "__main__":
    main()

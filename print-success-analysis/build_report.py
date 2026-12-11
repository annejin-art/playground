"""Render report.html from results.json (run analysis.py first)."""
import json, html
R = json.load(open('results.json'))
pct = lambda x, d=0: f"{x*100:.{d}f}%"
num = lambda x: f"{x:,.0f}"
E = html.escape

prev = {str(x['key']): x for x in R['by_prev']}
sa, fa = prev['SUCCESS']['succ'], prev['FAILURE']['succ']
mult = (1 - fa) / (1 - sa)
rb = R['retry_behaviour']; c10 = R['concentration'][1]; wq = R['worst_quintile']
la = R['logit_all']; lm = R['logit_matched']; ex = R['experiment']; op = {o['scenario']: o for o in R['opportunity']}
rig, tou = R['mat_FLRG1011'], R['mat_FLTO2002']
eng = next(x for x in R['by_family'] if x['key'] == 'Engineering')

def bars(rows, ref=None, lo=0):
    """rows: list of (label, value 0-1, note, hot)"""
    out = []
    for lab, v, note, hot in rows:
        w = max(0, (v - lo) / (1 - lo)) * 100
        out.append(f'<div class="row"><span class="lab">{E(lab)}</span><span class="track"><span class="bar{" hot" if hot else ""}" style="width:{w:.1f}%"></span>'
                   f'{f"<span class=ref style=left:{(ref-lo)/(1-lo)*100:.1f}%></span>" if ref else ""}</span><span class="val">{pct(v)}</span><span class="note">{E(note)}</span></div>')
    return '<div class="bars">' + ''.join(out) + '</div>'

cascade = bars([('After a success', sa, f"n={num(prev['SUCCESS']['known'])}", False),
                ('First print in window', prev['nan']['succ'], f"n={num(prev['nan']['known'])}", False),
                ('After an unknown outcome', prev['UNKNOWN']['succ'], f"n={num(prev['UNKNOWN']['known'])}", False),
                ('After a failure', fa, f"n={num(prev['FAILURE']['known'])}", True),
                ('After two failures in a row', R['after_two']['11']['succ'], f"n={num(R['after_two']['11']['n'])}", True)])
retry = bars([('Changed the job, waited >30 min', rb['changed_job|later']['succ'], f"n={rb['changed_job|later']['n']}", False),
              ('Changed the job, within 30 min', rb['changed_job|within_30m']['succ'], f"n={rb['changed_job|within_30m']['n']}", False),
              ('Same job, waited >30 min', rb['same_job|later']['succ'], f"n={rb['same_job|later']['n']}", True),
              ('Same job, reprinted within 30 min', rb['same_job|within_30m']['succ'], f"n={rb['same_job|within_30m']['n']}", True)])
mats = sorted(R['by_material'], key=lambda x: x['succ'])[:8]
matbars = bars([(x['key'], x['succ'], f"n={num(x['known'])}", x['succ'] < 0.87) for x in mats], ref=R['success_rate'], lo=0.5)
hw = [x for x in R['by_product_set'] if x['key'] in ('Form 4', 'Form 4B', 'Form 4L', 'Form 3', 'Form 3B', 'Form 3L')]
hwbars = bars([(x['key'], x['succ'], f"n={num(x['known'])}", x['key'].endswith('L')) for x in sorted(hw, key=lambda x: -x['succ'])], ref=R['success_rate'], lo=0.5)
conc = ''.join(f'<div class="row"><span class="lab">Top {int(x["top"]*100)}% of printers ({x["assets"]})</span><span class="track"><span class="bar hot" style="width:{x["fail_share"]*100:.1f}%"></span><span class="bar ghost" style="width:{x["print_share"]*100:.1f}%"></span></span><span class="val">{pct(x["fail_share"])}</span><span class="note">of failures, {pct(x["print_share"])} of prints</span></div>' for x in R['concentration'])
weekly = ''.join(f'<tr><td>w/c {w["week"][5:]}</td><td>{num(w["n"])}</td><td>{pct(w["succ"],1)}</td><td>{pct(R["weekly_mix_adj"][w["week"]],1)}</td></tr>' for w in R['weekly'])
sect = ''.join(f'<tr><td>{E(x["key"])}</td><td>{pct(x["succ"],1)}</td><td>{num(x["known"])}</td><td>{"ref" if x["key"]=="Dental" else f"{lm[x["key"]]["OR"]:.2f} ({lm[x["key"]]["lo"]:.2f}–{lm[x["key"]]["hi"]:.2f})"}</td></tr>' for x in R['by_sector'])
opps = ''.join(f'<tr><td>{o["scenario"]}</td><td>{pct(fa)} → {pct(o["target"])}</td><td>{num(o["avoided"])}</td><td>+{o["pp"]*100:.1f} pp → {pct(o["new_rate"],1)}</td><td>{num(o["hours"])} h · {o["ml"]/1000:,.0f} L</td></tr>' for o in R['opportunity'])

doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Print success diagnostic</title>
<meta name="claude:search" content="An analytics report on 3D print success rates for October, written for revenue and operations leaders. It diagnoses where print failures come from, sizes the opportunity, and proposes a randomised experiment and go-to-market play. Laid out like a newspaper data story with a red headline figure, horizontal bar charts and compact tables.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;800&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e1116);--ink:light-dark(#111,#eef0f3);--mut:light-dark(#5b6169,#a3a9b1);--line:light-dark(#e3e5e8,#262b33);--red:#e6261f;--blue:light-dark(#0a5cff,#5b93ff);--amber:#ffb400;--green:#00a05a;--panel:light-dark(#f4f5f7,#161a21)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Figtree,system-ui,sans-serif;overflow-x:clip}}
.band{{padding-block:clamp(28px,4vw,56px);padding-inline:max(5vw,16px)}}
.wrap{{max-width:1240px;margin:0 auto}}
.hero{{background:var(--red);color:#fff}}
.hero h1{{font-weight:800;font-size:clamp(32px,5vw,52px);line-height:1.05;margin:0 0 14px;max-width:22ch}}
.hero p{{max-width:68ch;margin:0;font-size:17px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:24px;margin-top:28px}}
.kpi b{{display:block;font-size:clamp(30px,4vw,44px);font-weight:800;line-height:1}}
.kpi span{{font-size:14px;opacity:.92}}
h2{{font-weight:800;font-size:clamp(24px,3vw,34px);line-height:1.1;margin:0 0 10px}}
h3{{font-weight:600;font-size:19px;margin:26px 0 6px}}
p,li{{max-width:72ch}} .mut{{color:var(--mut);font-size:14px}}
nav{{display:flex;gap:18px;overflow-x:auto;padding:12px max(5vw,16px);border-bottom:1px solid var(--line);font-weight:600;white-space:nowrap}}
nav a{{color:var(--ink);text-decoration:none;flex:none}} nav a:hover{{color:var(--red)}}
.summary{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:28px}}
.summary div{{border-top:4px solid var(--ink);padding-top:12px}} .summary div:first-child{{border-color:var(--red)}}
.summary b{{display:block;font-size:19px;line-height:1.25;margin-bottom:6px}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(460px,100%),1fr));gap:40px}}
.bars{{display:grid;gap:8px;margin:14px 0}}
.row{{display:grid;grid-template-columns:minmax(120px,15em) minmax(0,1fr) 3.4em minmax(0,8em);gap:10px;align-items:center;font-size:15px}}
.track{{position:relative;height:22px;background:var(--panel)}}
.bar{{position:absolute;inset:0 auto 0 0;background:var(--blue)}} .bar.hot{{background:var(--red)}} .bar.ghost{{background:var(--ink);opacity:.35;height:8px;top:7px}}
.ref{{position:absolute;top:-4px;bottom:-4px;border-left:2px dashed var(--ink)}}
.val{{font-weight:800;text-align:right}} .note{{color:var(--mut);font-size:13px}}
@media(max-width:600px){{.row{{grid-template-columns:minmax(0,1fr) 3.4em;}} .row .track{{grid-column:1/-1;grid-row:2}} .row .note{{display:none}}}}
table{{border-collapse:collapse;width:100%;font-size:15px}} th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}} th{{font-weight:600;color:var(--mut)}}
.panel{{background:var(--panel)}}
.exp{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:20px}}
.exp div b{{display:block;color:var(--red);margin-bottom:4px}}
.flag li{{margin-bottom:6px}}
pre,.scroll{{overflow-x:auto}} pre{{background:var(--panel);padding:14px;font-size:13px}}
code{{overflow-wrap:anywhere}} html{{scroll-padding-top:20px}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>

<header class="band hero"><div class="wrap">
<h1>Failures cluster: one bad print triggers the next</h1>
<p>October 2026, {num(R['rows_print'])} SLA print jobs on {num(R['assets_in_print'])} printers. Fleet success is {pct(R["success_rate"],1)} and stayed within about 1.5 points all month. The gap sits in a small set of printers stuck in retry loops. That makes it a targeting problem we can test.</p>
<div class="kpis">
<div class="kpi"><b>{pct(R['success_rate'],1)}</b><span>print success rate (known outcomes)</span></div>
<div class="kpi"><b>{pct(fa)}</b><span>success on the print right after a failure, vs {pct(sa)} after a success</span></div>
<div class="kpi"><b>{pct(c10['fail_share'])}</b><span>of failures come from {pct(c10['top'])} of printers</span></div>
<div class="kpi"><b>+{op['Mid']['pp']*100:.1f} pp</b><span>mid-case lift if post-failure recovery reaches {pct(op['Mid']['target'])}</span></div>
</div></div></header>

<nav class="scroll"><a href="#summary">Summary</a><a href="#frame">Frame</a><a href="#data">Data checks</a><a href="#diagnose">Diagnosis</a><a href="#challenge">Challenge</a><a href="#size">Opportunity</a><a href="#recommend">Recommendation</a><a href="#limits">Limits</a><a href="#code">Code</a></nav>

<section class="band" id="summary"><div class="wrap">
<h2>Executive summary</h2>
<div class="summary">
<div><b>Failures snowball.</b>After a failure, the next print succeeds {pct(fa)} of the time; after two failures, {pct(R['after_two']['11']['succ'])}. Successes run at {pct(sa)}. {pct(R['fails_that_follow_fail'])} of all failures come straight after another failure. The effect holds after controlling for material, job size and printer history (odds ratio {la['prev_failure']['OR']:.1f}).</div>
<div><b>A small group of printers drives it.</b>{c10['assets']} printers ({pct(c10['top'])}) produce {pct(c10['fail_share'])} of failures. {pct(R['after_fail_in_top10_share'])} of post-failure prints happen on these printers. Engineering resins (Rigid 10K at {pct(rig['succ'])}, Tough 2000 V2 at {pct(tou['succ'])}), very large jobs and L-format printers make it worse. Industry sector does not, once you control for those.</div>
<div><b>Test a "recover after the first failure" intervention.</b>Run it as a printer-level randomised test of guided recovery plus expert outreach, triggered by a failed print. Mid case: about {num(op['Mid']['avoided'])} fewer failures a month in this sample, +{op['Mid']['pp']*100:.1f} pp fleet success, and about {num(op['Mid']['hours'])} printer-hours saved. Readout in about {ex['weeks']:.0f} weeks. Use the same signal to target customer success and engineering-resin sales.</div>
</div></div></section>

<section class="band panel" id="frame"><div class="wrap">
<h2>1 · Frame: what we measured and why</h2>
<div class="grid2"><div>
<h3>Question and decision</h3>
<p><b>Question:</b> where can we raise print success rate? <b>Decision:</b> pick at least one go-to-market play or experiment to fund next quarter.</p>
<h3>Metrics</h3>
<ul><li><b>Primary:</b> print success rate = SUCCESS ÷ (SUCCESS + FAILURE), per print job.</li>
<li><b>Guardrails:</b> unknown-outcome rate ({pct(R['unknown_rate'])} today), prints per active printer (usage must not fall), resin volume per printer, support-contact volume and cost.</li>
<li><b>Sensitivity metric:</b> <code>is_vote_success</code>, which counts unknowns as not-success ({pct(R['vote_rate'],1)}).</li></ul>
</div><div>
<h3>Baseline and granularity</h3>
<p>The baseline is October 2026, the only month available. We compare week over week, segment against segment, and each print against the printer's previous print. The unit is the print job. Segments come from the asset table, which joins for a third of jobs.</p>
<h3>Hypotheses tested</h3>
<ul><li>H1 Material: hard resins fail more. <b>Supported.</b></li><li>H2 Job size: large or tall jobs fail more. <b>Supported, modest.</b></li><li>H3 Hardware: L-format printers fail more. <b>Supported, matched subset only.</b></li><li>H4 Segment: some industries struggle. <b>Not supported once mix is controlled.</b></li><li>H5 Cascade: failure begets failure. <b>Strongly supported, causal mechanism untested.</b></li><li>H6 Experience: newer or low-use printers fail more. <b>Supported, confounded.</b></li><li>H7 Trend: success fell in October. <b>A small dip, mostly flat.</b></li></ul>
</div></div></div></section>

<section class="band" id="data"><div class="wrap">
<h2>2 · Data checks: usable, with three caveats</h2>
<div class="scroll"><table class="stack"><thead><tr><th>Check</th><th>Result</th><th>Impact</th></tr></thead><tbody>
<tr><td>Row grain</td><td>print table: 1 row = 1 print job ({num(R['rows_print'])}); asset table: 1 row = 1 printer asset ({num(R['rows_asset'])}, all SLA, all US)</td><td>OK</td></tr>
<tr><td>Duplicates</td><td>{R['dup_rows']} duplicate (asset, start time) pairs; asset_id is unique in the asset table</td><td>OK</td></tr>
<tr><td>Date coverage</td><td>{R['date_min'][:10]} to {R['date_max'][:10]}: one month</td><td>No seasonality or year-on-year comparison possible</td></tr>
<tr><td>Outcome reconciliation</td><td>{num(R['n_success'])} success + {num(R['n_fail'])} failure + {num(R['n_unknown'])} unknown = {num(R['rows_print'])} ✓. <code>is_vote_success</code> matches the outcome on 99.95% of known rows.</td><td><b>{pct(R['unknown_rate'])} unknown.</b> Unknowns cluster in prints under 15 minutes, so many are likely cancellations. Worst case, if every unknown were a failure: {pct(R['worst_case_success'],1)}.</td></tr>
<tr><td>Join coverage</td><td>Only {num(R['assets_matched'])} of {num(R['assets_in_print'])} printers ({pct(R['assets_matched']/R['assets_in_print'])}) and {pct(R['rows_matched']/R['rows_print'])} of print rows match the asset table</td><td><b>Segment and hardware findings rest on a third of the data.</b> The asset table may be US-only while prints are global (unconfirmed).</td></tr>
<tr><td>Printer serial</td><td>{num(R['serials_multi_account'])} serials map to more than one account (anonymised names)</td><td>We use asset_id only</td></tr>
<tr><td>Timestamps</td><td>{R['neg_duration']} jobs end before they start; {R['missing_end']} have no end time</td><td>Excluded from duration and cost figures only</td></tr>
<tr><td>Material family blank</td><td>{num(R['open_material_mode'])} rows are "Open Material Mode" (third-party resin)</td><td>Kept as their own group</td></tr>
<tr><td>Leakage</td><td>Print duration is a result of failure (failed jobs stop early)</td><td>Not used as a driver</td></tr>
</tbody></table></div></div></section>

<section class="band panel" id="diagnose"><div class="wrap">
<h2>3 · Diagnosis: where the failures come from</h2>
<div class="grid2"><div>
<h3>After one failure, the next print is ~{mult:.0f}× more likely to fail</h3>
<p class="mut">Next-print success rate, by the outcome of the same printer's previous print</p>
{cascade}
<p>This is not only a bad-printer effect. Among the worst fifth of printers, ranked by their failure rate on <i>other</i> prints, the next print succeeds {pct(wq['after_fail'])} after a failure and {pct(wq['after_succ'])} after a success. In the logistic model with material, size and printer-volume controls, the odds ratio is {la['prev_failure']['OR']:.1f} ({la['prev_failure']['lo']:.1f}–{la['prev_failure']['hi']:.1f}), with errors clustered by printer.</p>
</div><div>
<h3>Reprinting the same job right away rarely works</h3>
<p class="mut">Success of the print that follows a failure, by what the user did next</p>
{retry}
<p>{pct(R['retry_same_job_share'])} of users reprint essentially the same job (same resin, volume within ±10%), and {pct(R['retry_fast_share'])} restart within 30 minutes. Users who change something do better. This is observational: users who change the job may differ from those who don't.</p>
</div></div>
<div class="grid2"><div>
<h3>{pct(c10['top'])} of printers produce {pct(c10['fail_share'])} of failures</h3>
<p class="mut">Red: share of failures. Grey line: share of prints.</p>
<div class="bars">{conc}</div>
<p>{num(R['assets_any_fail'])} of {num(R['assets_known'])} printers had any failure. Half of printers with 10 or more prints fail under 4% of the time.</p>
</div><div>
<h3>Rigid 10K and Tough resins trail the fleet</h3>
<p class="mut">Success rate for the eight worst materials (100+ known outcomes each). Dashed line = fleet {pct(R['success_rate'],1)}.</p>
{matbars}
<p>Rigid 10K's {pct(rig['succ'])} is largely a cascade story. It is used on just {rig['assets']} printers, and its success after a prior success is {pct(rig['after_succ'])}. Engineering resins are {pct(eng['known']/(R['n_success']+R['n_fail']))} of known prints but {pct(eng['fail_share'])} of failures. The top decile of job volume (>207 ml) succeeds {pct(R['by_volume_decile'][-1]['succ'])} of the time (adjusted OR {la['big_job']['OR']:.1f}).</p>
</div></div>
<div class="grid2"><div>
<h3>L-format printers fail more, even with the same resin and job size</h3>
<p class="mut">Matched subset ({pct(R['rows_matched']/R['rows_print'])} of rows). Dashed line = fleet.</p>
{hwbars}
<p>Form 4L adjusted OR {lm['Form 4L']['OR']:.2f} ({lm['Form 4L']['lo']:.2f}–{lm['Form 4L']['hi']:.2f}) vs Form 4, after controlling for material, size, previous outcome and sector.</p>
</div><div>
<h3>October was flat, with a small dip in week 3</h3>
<div class="scroll"><table><thead><tr><th>Week</th><th>Prints</th><th>Success</th><th>Mix-adjusted</th></tr></thead><tbody>{weekly}</tbody></table></div>
<p>The dip from 93.0% to 91.6% is statistically detectable (χ² p={R['weekly_chi2_p']:.3f}). It survives adjusting for material and job-size mix, so mix doesn't explain it. It is small next to the structural gaps above, and one month can't tell a trend from noise.</p>
</div></div></div></section>

<section class="band" id="challenge"><div class="wrap">
<h2>4 · Challenge: what holds up and what doesn't</h2>
<div class="grid2"><div>
<h3>Segment gaps are mostly mix</h3>
<p>Raw sector success ranges from 75% to 95%. Once resin, job size and previous outcome are held constant, no sector differs significantly from Dental, except Prosumer (n=140, weak). Manufacturing looks worse because it prints engineering resins on L-format machines. Its people are not the problem. <b>Segment-level and aggregate findings agree once mix is controlled.</b></p>
<div class="scroll"><table class="stack"><thead><tr><th>Sector (matched)</th><th>Raw success</th><th>Known prints</th><th>Adjusted OR vs Dental (95% CI)</th></tr></thead><tbody>{sect}</tbody></table></div>
</div><div>
<h3>Evidence ledger</h3>
<ul class="flag">
<li><b>Established (association):</b> failures cluster in time and by printer; hard resins, big jobs and L-format printers carry higher risk; sector gaps are mix.</li>
<li><b>Plausible, not proven:</b> that changing the job after a failure <i>causes</i> recovery. Selection bias is likely: some failures, such as hardware faults or a damaged tank, can't be fixed by changing settings.</li>
<li><b>Could bias results:</b> unknown outcomes are {pct(R['unknown_by_prev']['FAILURE'])} after a failure vs {pct(R['unknown_by_prev']['SUCCESS'])} after a success. Treating unknowns as failures makes the cascade bigger, not smaller ({pct(R['vote_cascade']['after_failure_outcome'])} vs {pct(R['vote_cascade']['after_success_outcome'])}).</li>
<li><b>Not in the data:</b> failure reason codes, tank or resin-cartridge age, firmware, PreForm settings (supports, orientation), customer support contacts, account revenue.</li>
<li><b>What would establish causality:</b> a randomised intervention at the moment of failure (below). Logging failure reason codes would let us target the treatment.</li>
</ul></div></div></div></section>

<section class="band panel" id="size"><div class="wrap">
<h2>5 · Opportunity: up to +1.3 pp fleet success</h2>
<p>Basis: {num(R['after_fail_n'])} known-outcome prints a month follow a failure, succeeding at {pct(fa)}. A failed job costs on average {R['fail_hours_per']:.1f} printer-hours and {R['fail_ml_per']:.0f} ml of planned resin. October total: {num(R['n_fail'])} failures, {num(R['fail_hours'])} printer-hours, {R['fail_ml']/1000:,.0f} L.</p>
<div class="scroll"><table class="stack"><thead><tr><th>Scenario</th><th>Post-failure success</th><th>Failures avoided / month</th><th>Fleet success</th><th>Capacity and resin recovered / month</th></tr></thead><tbody>{opps}</tbody></table></div>
<p class="mut">Assumptions: the Low target is about a third of the observed gap. The Mid target, 72%, is roughly what users who changed the job achieved. The High target, 80%, approaches the worst-printer rate after a success. Planned resin overstates what a failed job actually uses, because jobs stop early. These figures cover only the sampled printers in this file. Second-order gains, from stopping a second or third failure, are not counted, so the estimate is conservative. We have no revenue data, so there is no dollar figure. Multiply avoided failures by resin price and churn sensitivity to get one.</p>
</div></section>

<section class="band" id="recommend"><div class="wrap">
<h2>6 · Recommendation: run the "first-failure recovery" test, then scale it into a customer success play</h2>
<div class="exp">
<div><b>Hypothesis</b>Prompt guided recovery right after a failed print (check tank and build plate, adjust supports and orientation, split oversized jobs) and offer expert help after a second failure. This lifts next-print success from {pct(fa)} to at least {pct(fa+ex['mde'])}.</div>
<div><b>Design</b>Randomise at printer level, 50/50, triggered by the first FAILURE. Treatment: in-app or email recovery checklist tuned to the resin and job, plus an applications-engineer or customer success call after the 2nd consecutive failure. Control: business as usual.</div>
<div><b>Primary metric</b>Success rate of the next known-outcome print after the trigger. Secondary: failures per printer over 14 days, and time to next success.</div>
<div><b>Guardrails</b>Prints per printer over 14 days must not fall. Unknown-outcome rate must not rise. Watch resin reorder volume and support cost per treated printer.</div>
<div><b>Size and duration</b>{num(ex['n_per_arm'])} trigger events per arm for a +5 pp minimum detectable effect (α=0.05, power 0.8). That is {num(ex['n_per_arm_deff'])} with a 1.5× design effect for repeat events on a printer. At about {num(ex['events_per_month'])} events a month across {num(ex['assets_with_events'])} printers, the test runs about {ex['weeks']:.0f} weeks.</div>
<div><b>Pre-registered cuts</b>Engineering vs general resins; jobs over 207 ml; L-format vs standard printers; first failure vs repeat. These say where to aim the scaled version.</div>
</div>
<h3>Go-to-market plays to prepare alongside the test</h3>
<ol>
<li><b>Customer success "at-risk printer" queue.</b> Flag printers with 2+ consecutive failures, or a rolling failure rate above 20%, to customer success weekly. Today that is roughly the top 10% of printers. They produce {pct(c10['fail_share'])} of failures and are likely churn and NPS risk. Each call gets the printer's resin and job-size context.</li>
<li><b>Engineering-resin onboarding.</b> Bundle a first-print session or application guide with Rigid 10K and Tough 2000 orders. This is a sales-led attach for Manufacturing and Medical Device accounts, aimed at the first-use dip (first job on a new resin succeeds {pct(R['first_on_material']['first'])} vs {pct(R['first_on_material']['repeat'])}).</li>
<li><b>L-format readiness.</b> Use large-format printer sales to pre-qualify job size and resin and set expectations. Route Form 4L and 4BL users with big engineering-resin jobs into the recovery flow first.</li>
</ol>
<p><b>Owners (proposed):</b> Ops Strategy owns the test design and readout. Product or software owns the in-app trigger. Customer success owns the outreach arm. Sales enablement owns the resin onboarding bundle, scaled only if the test wins.</p>
</div></section>

<section class="band panel" id="limits"><div class="wrap">
<h2>Limitations and next steps</h2>
<ul>
<li>One month of data: no seasonality, and the week-3 dip can't be called a trend.</li>
<li>Only {pct(R['rows_matched']/R['rows_print'])} of prints join to the asset table, so hardware and sector results are directional. Confirm with the data owner why {num(R['assets_in_print']-R['assets_matched'])} printers are missing.</li>
<li>{pct(R['unknown_rate'])} of outcomes are unknown. Ask engineering what produces a null <code>print_run_success</code> (cancel, offline, firmware).</li>
<li>No failure reason codes, consumable age, settings, support or revenue data. Join these next to turn the checklist into targeted fixes and to put a dollar value on the opportunity.</li>
<li>All drivers are correlational. Only the proposed experiment can show that intervening changes outcomes.</li>
</ul></div></section>

<section class="band" id="code"><div class="wrap">
<h2>Reproduce</h2>
<p>Every number on this page comes from <code>results.json</code>, which <code>analysis.py</code> writes. Place the two CSVs in <code>data/</code> as <code>base_asset.csv</code> and <code>base_print.csv</code>, then run:</p>
<pre>pip install pandas numpy statsmodels scipy matplotlib
python analysis.py       # results.json + charts/*.png
python build_report.py   # report.html</pre>
<p class="mut">Definitions: success rate excludes unknown outcomes. "Previous outcome" means the same asset's previous print, ordered by start time. Logistic models cluster standard errors by asset_id. Top-10% printers are ranked by failure count among printers with known outcomes.</p>
</div></section>
</body></html>"""
open('report.html', 'w').write(doc)
print('report.html', len(doc))

// Build print_success_diagnostic.pptx from results.json (run analysis.py first).
// Usage: NODE_PATH=<dir with pptxgenjs> node build_deck.js <path to pptx skill apply_theme.js>
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);
const R = JSON.parse(fs.readFileSync("results.json", "utf8"));
const LV = JSON.parse(fs.readFileSync("levers.json", "utf8")); // written by levers.py
// Realistic capture of each lever's ceiling: assumptions, stated on the lever slide
const CAP = { cascade: [0.15, 0.35], resin: [0.25, 0.5], unknown_chain: [0.15, 0.35], jobsize: [0.25, 0.5], large_format: [0.25, 0.5], ramp: [0.25, 0.5] };
const rl = (k) => `${(LV[k].pp * CAP[k][0] * 100).toFixed(1)}–${(LV[k].pp * CAP[k][1] * 100).toFixed(1)} pts`;

// Theme taken from the printer hardware: orange UV cover, black touchscreen, brushed-aluminium base
const THEME = {
  name: "Print success",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "161616", lt1: "FFFFFF", dk2: "3B3B3B", lt2: "ECEAE6",
    accent1: "E8501A", accent2: "8A8780", accent3: "F4A26B", accent4: "C4C1BA",
    accent5: "A3360C", accent6: "5C5A55", hlink: "E8501A", folHlink: "A3360C",
  },
};
const H = THEME.colors;
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`;
const num = (x) => Math.round(x).toLocaleString("en-US");
const img = (f) => "image/png;base64," + fs.readFileSync("assets/" + f).toString("base64");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Print success diagnostic";
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "Title",
  background: { color: "FEFDF9" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.0, w: 5.2, h: 3.0, fontSize: 40, bold: true, color: C.text1, align: "left", valign: "bottom", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 4.3, w: 5.0, h: 1.6, fontSize: 16, color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: C.background1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 30, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "Print success diagnostic · October 2026", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent2, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent2, align: "right" },
});
pres.defineSlideMaster({
  title: "Closing dark",
  background: { color: C.text1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.8, w: 12.1, h: 1.4, fontSize: 40, bold: true, color: C.background1, align: "left", valign: "bottom", margin: 0 }, text: "" } },
  ],
});

// ---------- helpers ----------
const txt = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, fontSize: 14, color: C.text2, valign: "top", margin: 0, paraSpaceAfter: 6 }, o));
const card = (s, x, y, w, h, fill = C.background2, name = "card") =>
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { type: "none" }, rectRadius: 0.12, objectName: name });
const stat = (s, x, y, w, big, small, color = C.accent1) => {
  txt(s, big, { x, y, w, h: 0.8, fontSize: 40, bold: true, color, fontFace: THEME.headFontFace, valign: "bottom" });
  txt(s, small, { x, y: y + 0.85, w, h: 0.7, fontSize: 13, color: C.text2 });
};
const AX = { catAxisLabelColor: H.dk2, valAxisLabelColor: H.accent2, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  dataLabelFontFace: "+mn-lt", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 12, dataLabelColor: H.dk1,
  valGridLine: { color: "E2E0DB", size: 0.5 }, catGridLine: { style: "none" }, titleFontFace: "+mn-lt" };
const note = (s, t) => s.addNotes(t);

const prev = Object.fromEntries(R.by_prev.map((x) => [String(x.key), x]));
const sa = prev.SUCCESS.succ, fa = prev.FAILURE.succ, two = R.after_two["11"].succ;
const c10 = R.concentration[1], wq = R.worst_quintile, la = R.logit_all, lm = R.logit_matched, ex = R.experiment;
const rig = R.mat_FLRG1011, tou = R.mat_FLTO2002, rb = R.retry_behaviour;
const eng = R.by_family.find((x) => x.key === "Engineering");
const known = R.n_success + R.n_fail;
const ps = Object.fromEntries(R.by_product_set.map((x) => [x.key, x]));

// ---------- 1. title ----------
pres.addSection({ title: "Summary" });
let s = pres.addSlide({ masterName: "Title", sectionTitle: "Summary" });
s.addText("Print success: recover the signal, then break the failure chains", { placeholder: "title" });
s.addText(`October 2026 · ${num(R.rows_print)} SLA print jobs on ${num(R.assets_in_print)} printers\nFor the Chief Revenue Officer and Head of Ops Strategy`, { placeholder: "body" });
s.addImage({ data: img("form4-series.png"), x: 6.0, y: 1.2, w: 7.1, h: 7.1 * 856 / 1334, objectName: "printer lineup",
  altText: "Three resin 3D printers with orange covers, small to large" });
note(s, "Purpose: pick at least one go-to-market play or experiment to raise print success rate. Every number comes from results.json, produced by analysis.py.");

// ---------- 2. exec summary ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Summary" });
s.addText("Fix the measurement, then attack repeat failures and engineering resins", { placeholder: "title" });
[
  [pct(R.success_rate, 1), "fleet print success rate, on jobs with a recorded outcome"],
  [pct(R.unknown_rate), `of jobs have no recorded outcome: ${R.unk.unk_vs_fail.toFixed(1)}× as many as recorded failures`],
  [pct(fa), `next-print success right after a failure, vs ${pct(sa)} after a success`],
  [`+${(LV.all.pp * 100).toFixed(1)} pts`, "the most all identified levers can add, net of overlap: short of a 5-point goal"],
].forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.45, 2.8, b, l));
const ex3 = [
  ["1 · Recover the missing signal", `${num(R.unk.n)} jobs have no outcome. Most ran about as long as a success (median ${R.unk.med_h.toFixed(1)} h vs ${R.unk.succ_med_h.toFixed(1)} h), so they look like finished prints never recorded. A 5-point goal can't be set or tracked without them.`],
  ["2 · Repeat-failure intervention", `The biggest lever. After a failure the next print succeeds ${pct(fa)}. Breaking the chain is worth up to +${(LV.cascade.pp * 100).toFixed(1)} pts; realistically +${rl("cascade")}. Test in-app recovery and expert calls by printer.`],
  ["3 · Engineering-resin support", `The second lever. Rigid 10K (${pct(rig.succ)}) and Tough resins carry up to ${num(LV.resin.avoided)} failures a month (+${(LV.resin.pp * 100).toFixed(1)} pts ceiling). Presets, starter kits and applications support: realistically +${rl("resin")}.`],
];
ex3.forEach(([h, b], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 3.55, 3.85, 3.15, i === 0 ? C.accent1 : C.background2, "summary card " + (i + 1));
  txt(s, h, { x: x + 0.3, y: 3.8, w: 3.25, h: 0.75, fontSize: 18, bold: true, color: i === 0 ? C.background1 : C.text1, fontFace: THEME.headFontFace });
  txt(s, b, { x: x + 0.3, y: 4.65, w: 3.25, h: 1.95, fontSize: 14, color: i === 0 ? C.background1 : C.text2 });
});

// ---------- 3. frame ----------
pres.addSection({ title: "Frame and data" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Frame and data" });
s.addText("We tested seven hypotheses against one month of print outcomes", { placeholder: "title" });
card(s, 0.6, 1.5, 5.3, 5.2, C.background2, "frame card");
txt(s, [
  { text: "Question", options: { bold: true, color: C.text1, breakLine: true } },
  { text: "Where can we raise print success rate?", options: { breakLine: true } },
  { text: "Decision", options: { bold: true, color: C.text1, breakLine: true } },
  { text: "Fund at least one GTM play or experiment next quarter", options: { breakLine: true } },
  { text: "Primary metric", options: { bold: true, color: C.text1, breakLine: true } },
  { text: "Success ÷ (success + failure), per print job", options: { breakLine: true } },
  { text: "Guardrails", options: { bold: true, color: C.text1, breakLine: true } },
  { text: `Unknown-outcome rate (${pct(R.unknown_rate)} today), prints per printer, resin volume, support cost`, options: { breakLine: true } },
  { text: "Baseline and grain", options: { bold: true, color: C.text1, breakLine: true } },
  { text: "October 2026, by print job; week over week, segment vs segment, print vs the printer's previous print" },
], { x: 0.9, y: 1.75, w: 4.7, h: 4.8, fontSize: 14 });
const hyp = [
  ["H1 Material: hard resins fail more", "Supported", C.accent1],
  ["H2 Job size: large or tall jobs fail more", "Supported, modest", C.accent1],
  ["H3 Hardware: L-format printers fail more", "Supported (matched third)", C.accent1],
  ["H4 Segment: some industries struggle", "Not supported after mix", C.accent2],
  ["H5 Cascade: failure begets failure", "Strongly supported", C.accent5],
  ["H6 Experience: low-use printers fail more", "Supported, confounded", C.accent2],
  ["H7 Trend: success fell in October", "Small dip, mostly flat", C.accent2],
];
hyp.forEach(([h, v, col], i) => {
  const y = 1.5 + i * 0.75;
  txt(s, h, { x: 6.3, y, w: 3.9, h: 0.6, fontSize: 14, color: C.text1, valign: "middle" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 10.3, y: y + 0.08, w: 2.4, h: 0.45, fill: { color: col }, line: { type: "none" }, rectRadius: 0.22, objectName: "verdict " + (i + 1) });
  txt(s, v, { x: 10.3, y: y + 0.08, w: 2.4, h: 0.45, fontSize: 12, bold: true, color: C.background1, align: "center", valign: "middle" });
});

// ---------- 4. data checks ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Frame and data" });
s.addText("The data is usable, but 22% of jobs are missing their outcome", { placeholder: "title" });
const hdr = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk1 } } });
const flag = (t) => ({ text: t, options: { bold: true, color: H.accent5 } });
const rows = [
  [hdr("Check"), hdr("Result"), hdr("Impact")],
  ["Row grain", `Print table: 1 row = 1 job (${num(R.rows_print)}). Asset table: 1 row = 1 printer (${num(R.rows_asset)}, all SLA, all US)`, "OK"],
  ["Reconciliation", `${num(R.n_success)} success + ${num(R.n_fail)} failure + ${num(R.n_unknown)} unknown = ${num(R.rows_print)}; no duplicate jobs`, "OK"],
  ["Unknown outcomes", `${pct(R.unknown_rate)} of jobs have no outcome. ${num(R.unk.ge15)} of ${num(R.unk.n)} ran 15+ min (median ${R.unk.med_h.toFixed(1)} h, near a success); only ${num(R.unk.lt5)} under 5 min look like aborts`, flag("Mostly unrecorded finished prints: fix before testing")],
  ["Join coverage", `${num(R.assets_matched)} of ${num(R.assets_in_print)} printers and ${pct(R.rows_matched / R.rows_print)} of jobs match the asset table`, flag("Hardware and sector results are directional")],
  ["Date coverage", "1–31 October 2026 only", flag("No seasonality or trend beyond one month")],
  ["Timestamps", `${R.neg_duration} jobs end before they start; ${R.missing_end} have no end time`, "Excluded from cost figures"],
  ["Leakage", "Duration is a result of failure (failed jobs stop early)", "Not used as a driver"],
];
s.addTable(rows, { x: 0.6, y: 1.5, w: 12.1, colW: [2.2, 6.0, 3.9], fontSize: 13, color: H.dk2, fontFace: "Calibri",
  border: { type: "solid", color: "D9D6D0", pt: 0.75 }, rowH: 0.62, valign: "middle", margin: 0.08 });

// ---------- 5. cascade ----------
pres.addSection({ title: "Diagnosis" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Diagnosis" });
s.addText(`After one failure, the next print is ~${Math.round((1 - fa) / (1 - sa))}× more likely to fail`, { placeholder: "title" });
const casc = [["After a success", sa], ["First print in window", prev.nan.succ], ["After unknown outcome", prev.UNKNOWN.succ], ["After a failure", fa], ["After two failures", two]];
s.addChart(pres.charts.BAR, [{ name: "Next-print success", labels: casc.map((c) => c[0]).reverse(), values: casc.map((c) => Math.round(c[1] * 100) / 100).reverse() }], {
  x: 0.6, y: 1.45, w: 7.4, h: 5.3, barDir: "bar", valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", showLegend: false, barGapWidthPct: 45,
  chartColors: [H.accent5, H.accent1, H.accent4, H.accent4, H.accent4], showTitle: true, title: "Next-print success rate, by the printer's previous outcome ",
  titleFontSize: 13, titleColor: H.dk2, ...AX });
card(s, 8.4, 1.45, 4.3, 5.3, C.background2, "cascade commentary");
txt(s, [
  { text: "Not just bad printers", options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: `In the worst fifth of printers, the next print succeeds ${pct(wq.after_fail)} after a failure vs ${pct(wq.after_succ)} after a success.`, options: { breakLine: true } },
  { text: "Survives controls", options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: `Odds ratio ${la.prev_failure.OR.toFixed(1)} (${la.prev_failure.lo.toFixed(1)}–${la.prev_failure.hi.toFixed(1)}) with material, job size and printer usage held constant; errors clustered by printer.`, options: { breakLine: true } },
  { text: "Why it matters", options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: `${pct(R.fails_that_follow_fail)} of all failures follow another failure. That is the moment to intervene.` },
], { x: 8.7, y: 1.7, w: 3.7, h: 4.9 });

// ---------- 6. retry behaviour ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Diagnosis" });
s.addText("Reprinting the same job right away is the most common and least effective response", { placeholder: "title", fontSize: 28 });
const rr = [["Changed job, waited >30 min", rb["changed_job|later"]], ["Changed job, within 30 min", rb["changed_job|within_30m"]], ["Same job, waited >30 min", rb["same_job|later"]], ["Same job, within 30 min", rb["same_job|within_30m"]]];
s.addChart(pres.charts.BAR, [{ name: "Success", labels: rr.map((r) => `${r[0]} (n=${r[1].n})`).reverse(), values: rr.map((r) => Math.round(r[1].succ * 100) / 100).reverse() }], {
  x: 0.6, y: 1.45, w: 7.9, h: 5.3, barDir: "bar", valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", showLegend: false, barGapWidthPct: 45,
  chartColors: [H.accent5, H.accent1, H.accent4, H.accent4], showTitle: true, title: "Success of the print after a failure, by what the user did next ",
  titleFontSize: 13, titleColor: H.dk2, ...AX });
stat(s, 9.0, 1.6, 3.7, pct(R.retry_same_job_share), "of users reprint essentially the same job (same resin, volume within ±10%)");
stat(s, 9.0, 3.4, 3.7, pct(R.retry_fast_share), "restart within 30 minutes of the failure");
txt(s, "Observational: users who change the job may differ from those who don't. The experiment tests whether prompting a change helps.", { x: 9.0, y: 5.3, w: 3.7, h: 1.4, fontSize: 12, color: C.accent2, italic: true });

// ---------- 7. concentration ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Diagnosis" });
s.addText(`${pct(c10.top)} of printers produce ${pct(c10.fail_share)} of failures`, { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Share of failures", labels: R.concentration.map((x) => `Top ${x.top * 100}% (${x.assets} printers)`), values: R.concentration.map((x) => Math.round(x.fail_share * 100) / 100) },
  { name: "Share of prints", labels: R.concentration.map((x) => `Top ${x.top * 100}% (${x.assets} printers)`), values: R.concentration.map((x) => Math.round(x.print_share * 100) / 100) },
], { x: 0.6, y: 1.45, w: 8.0, h: 5.3, barDir: "col", barGrouping: "clustered", valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", showLegend: true, legendPos: "t", legendFontFace: "+mn-lt", legendFontSize: 12, legendColor: H.dk2,
  chartColors: [H.accent1, H.accent4], barGapWidthPct: 60, ...AX });
stat(s, 9.1, 1.6, 3.6, num(R.assets_any_fail), `of ${num(R.assets_known)} printers had any failure in October`, C.text1);
stat(s, 9.1, 3.4, 3.6, pct(R.after_fail_in_top10_share), "of post-failure prints happen on the top-10% printers: a list customer success can work weekly");

// ---------- 8. materials ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Diagnosis" });
s.addText("Failures concentrate in engineering resins: Rigid 10K and Tough trail the fleet", { placeholder: "title", fontSize: 28 });
const mats = [...R.by_material].sort((a, b) => a.succ - b.succ).slice(0, 8);
s.addChart(pres.charts.BAR, [{ name: "Success", labels: mats.map((m) => `${m.key} (n=${num(m.known)})`).reverse(), values: mats.map((m) => Math.round(m.succ * 100) / 100).reverse() }], {
  x: 0.6, y: 1.45, w: 7.6, h: 5.3, barDir: "bar", valAxisMinVal: 0.5, valAxisMaxVal: 1, valAxisHidden: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", showLegend: false, barGapWidthPct: 40,
  chartColors: mats.map((m) => (m.succ < 0.87 ? H.accent1 : H.accent4)).reverse(), showTitle: true, title: `Success rate by resin, worst eight with 100+ outcomes (fleet = ${pct(R.success_rate, 1)})`,
  titleFontSize: 13, titleColor: H.dk2, ...AX });
card(s, 8.6, 1.45, 4.1, 5.3, C.background2, "materials commentary");
txt(s, [
  { text: `Engineering resins: ${pct(eng.known / known)} of prints, ${pct(eng.fail_share)} of failures`, options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: `Rigid 10K is mostly a cascade story: used on just ${rig.assets} printers, it succeeds ${pct(rig.after_succ)} when the previous print succeeded.`, options: { breakLine: true } },
  { text: `Tough 2000 V2 ${pct(tou.succ)} overall, ${pct(tou.after_succ)} after a success (adjusted OR ${la["Tough 2000 V2"].OR.toFixed(1)}).`, options: { breakLine: true } },
  { text: `Jobs over 207 ml succeed ${pct(R.by_volume_decile[9].succ)} (adjusted OR ${la.big_job.OR.toFixed(1)}).`, options: { breakLine: true } },
  { text: `First job on a new resin: ${pct(R.first_on_material.first)} vs ${pct(R.first_on_material.repeat)} on a familiar one.` },
], { x: 8.9, y: 1.7, w: 3.5, h: 4.9 });

// ---------- 9. hardware (Form 4 series) ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Diagnosis" });
s.addText("Across the Form 4 series, the large-format 4L fails most, even with the same resin and job size", { placeholder: "title", fontSize: 26 });
const hwRow = [["f4b.png", "Form 4B", ps["Form 4B"], 285 / 420], ["f4.png", "Form 4", ps["Form 4"], 320 / 430], ["f4l.png", "Form 4L", ps["Form 4L"], 455 / 525]];
hwRow.forEach(([f, name, d, ar], i) => {
  const x = 0.6 + i * 3.0, h = 3.0, w = h * ar;
  s.addImage({ data: img(f), x: x + (2.7 - Math.min(w, 2.7)) / 2, y: 1.5 + (3.0 - Math.min(h, 2.7 / ar)), w: Math.min(w, 2.7), h: Math.min(h, 2.7 / ar), objectName: name + " photo", altText: name + " printer" });
  txt(s, pct(d.succ), { x, y: 4.65, w: 2.7, h: 0.75, fontSize: 36, bold: true, align: "center", fontFace: THEME.headFontFace, color: name === "Form 4L" ? C.accent1 : C.text1 });
  txt(s, `${name} · ${num(d.known)} known outcomes`, { x, y: 5.45, w: 2.7, h: 0.4, fontSize: 13, align: "center", color: C.text2 });
});
card(s, 9.6, 1.5, 3.1, 5.2, C.background2, "hardware commentary");
txt(s, [
  { text: "Adjusted odds of failure vs Form 4", options: { bold: true, color: C.text1, fontSize: 15, breakLine: true } },
  { text: `Form 4L: ${lm["Form 4L"].OR.toFixed(2)} (${lm["Form 4L"].lo.toFixed(2)}–${lm["Form 4L"].hi.toFixed(2)})`, options: { breakLine: true } },
  { text: `Form 4BL: ${lm["Form 4BL"].OR.toFixed(2)} (${lm["Form 4BL"].lo.toFixed(2)}–${lm["Form 4BL"].hi.toFixed(2)})`, options: { breakLine: true } },
  { text: `Form 4B: ${lm["Form 4B"].OR.toFixed(2)} (${lm["Form 4B"].lo.toFixed(2)}–${lm["Form 4B"].hi.toFixed(2)})`, options: { breakLine: true } },
  { text: "Controls: resin, job size, previous outcome, sector.", options: { breakLine: true } },
  { text: `Caveat: based on the ${pct(R.rows_matched / R.rows_print)} of jobs that join to the asset table.`, options: { italic: true, color: C.accent2 } },
], { x: 9.85, y: 1.75, w: 2.65, h: 4.8, fontSize: 13 });
txt(s, "Raw success rates for the matched subset. Fleet average 92.3%.", { x: 0.6, y: 6.15, w: 8.7, h: 0.4, fontSize: 11, color: C.accent2 });

// ---------- 10. challenge ----------
pres.addSection({ title: "Challenge" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Challenge" });
s.addText("Sector gaps are mix; the weekly dip is small; the cascade holds", { placeholder: "title" });
const sec = R.by_sector.filter((x) => x.key !== "Unclassified");
const secRows = [[hdr("Sector (matched)"), hdr("Raw success"), hdr("Adjusted OR vs Dental")]].concat(
  sec.map((x) => [x.key, pct(x.succ, 1), x.key === "Dental" ? "reference" : `${lm[x.key].OR.toFixed(2)} (${lm[x.key].lo.toFixed(2)}–${lm[x.key].hi.toFixed(2)})`]));
s.addTable(secRows, { x: 0.6, y: 1.5, w: 6.4, colW: [3.0, 1.3, 2.1], fontSize: 12, color: H.dk2, fontFace: "Calibri", border: { type: "solid", color: "D9D6D0", pt: 0.75 }, rowH: 0.45, valign: "middle", margin: 0.06 });
txt(s, "Only Prosumer (n=140) differs significantly once resin, job size and previous outcome are held constant. Manufacturing looks worse because it prints engineering resins on large-format machines.", { x: 0.6, y: 5.0, w: 6.4, h: 1.6, fontSize: 13 });
s.addChart(pres.charts.LINE, [
  { name: "Raw", labels: R.weekly.map((w) => "w/c " + w.week.slice(5)), values: R.weekly.map((w) => +w.succ.toFixed(3)) },
  { name: "Mix-adjusted", labels: R.weekly.map((w) => "w/c " + w.week.slice(5)), values: R.weekly.map((w) => +R.weekly_mix_adj[w.week].toFixed(3)) },
], { x: 7.4, y: 1.45, w: 5.3, h: 3.4, valAxisMinVal: 0.88, valAxisMaxVal: 0.96, valAxisLabelFormatCode: "0%", dataLabelFormatCode: "0.0%", chartColors: [H.accent1, H.accent2], lineSize: 2.5, lineDataSymbolSize: 7,
  showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: H.dk2, showTitle: true, title: "Weekly success rate ", titleFontSize: 13, titleColor: H.dk2, ...AX });
txt(s, [
  { text: "Unknown outcomes don't explain the cascade. ", options: { bold: true, color: C.text1 } },
  { text: `Counting unknowns as failures widens it: ${pct(R.vote_cascade.after_failure_outcome)} vs ${pct(R.vote_cascade.after_success_outcome)}. The week-3 dip (93.0% → 91.6%) survives mix adjustment but is small, and one month can't confirm a trend.` },
], { x: 7.4, y: 5.0, w: 5.3, h: 1.7, fontSize: 13 });

// ---------- 11. lever ranking ----------
pres.addSection({ title: "Levers and recommendation" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Levers and recommendation" });
s.addText(`All identified levers together reach +${(LV.all.pp * 100).toFixed(1)} points, short of a 5-point goal`, { placeholder: "title", fontSize: 28 });
const LVS = [
  ["cascade", "Repeat failures"], ["resin", "Engineering resins"], ["unknown_chain", "After an unrecorded outcome"],
  ["jobsize", "Very large or tall jobs"], ["large_format", "Large-format printers*"], ["ramp", "New or low-use printers"],
];
const lvLabels = LVS.map(([k, n]) => n).reverse();
s.addChart(pres.charts.BAR, [
  { name: "Realistic (top of range)", labels: lvLabels, values: LVS.map(([k]) => +(LV[k].pp * CAP[k][1]).toFixed(4)).reverse() },
  { name: "Ceiling (gap fully closed)", labels: lvLabels, values: LVS.map(([k]) => +LV[k].pp.toFixed(4)).reverse() },
], { x: 0.6, y: 1.45, w: 7.8, h: 5.1, barDir: "bar", barGrouping: "clustered", valAxisMinVal: 0, valAxisMaxVal: 0.025, valAxisHidden: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.0%", showLegend: true, legendPos: "t", legendFontFace: "+mn-lt", legendFontSize: 12, legendColor: H.dk2,
  chartColors: [H.accent1, H.accent4], barGapWidthPct: 40, showTitle: true, title: "Fleet success-rate points each lever could add, ranked", titleFontSize: 13, titleColor: H.dk2, ...AX });
txt(s, "* Matched third of jobs only. Ceilings come from the controlled model: each driver set to its benchmark, one at a time. Realistic ranges assume 15–35% capture for outreach fixes and 25–50% for product and engineering fixes.", { x: 0.6, y: 6.55, w: 7.8, h: 0.45, fontSize: 10, color: C.accent2 });
card(s, 8.8, 1.45, 3.9, 5.3, C.background2, "lever commentary");
txt(s, [
  { text: `+${(LV.all.pp * 100).toFixed(1)} pts`, options: { bold: true, color: C.accent1, fontSize: 36, fontFace: THEME.headFontFace, breakLine: true } },
  { text: `Every lever fully closed, net of overlap: ${pct(R.success_rate, 1)} → ${pct(R.success_rate + LV.all.pp, 1)}.`, options: { breakLine: true } },
  { text: "+1.1 to +2.4 pts", options: { bold: true, color: C.text1, fontSize: 24, fontFace: THEME.headFontFace, breakLine: true } },
  { text: "Realistic stretch with levers 1–4 running in parallel.", options: { breakLine: true } },
  { text: "The rest of a 5-point goal sits in failures no lever explains, and in the 22% of jobs with no outcome. Recovering that signal comes first.", options: { bold: true, color: C.text1 } },
], { x: 9.1, y: 1.7, w: 3.3, h: 4.9, fontSize: 14, paraSpaceAfter: 8 });

// ---------- 12. measurement first ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Levers and recommendation" });
s.addText("Step 1: recover the missing signal before testing anything", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "Median run time", labels: ["Recorded failure", "No recorded outcome", "Recorded success"], values: [R.unk.fail_med_h, R.unk.med_h, R.unk.succ_med_h].map((v) => +v.toFixed(2)) }], {
  x: 0.6, y: 1.45, w: 4.6, h: 3.6, barDir: "col", valAxisMinVal: 0, valAxisMaxVal: 2, valAxisHidden: true, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0" h"',
  showLegend: false, chartColors: [H.accent4, H.accent1, H.accent4], barGapWidthPct: 50, showTitle: true, title: "Median run time per job (hours)", titleFontSize: 13, titleColor: H.dk2, ...AX });
stat(s, 0.6, 5.0, 2.2, num(R.unk.n), `jobs with no outcome: ${R.unk.unk_vs_fail.toFixed(1)}× recorded failures`);
stat(s, 3.0, 5.0, 2.2, pct(R.unk.unk_after_unk), "of jobs after an unrecorded one are also unrecorded", C.text1);
card(s, 5.6, 1.45, 7.1, 5.3, C.background2, "measurement actions");
txt(s, [
  { text: "Why it matters", options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: `${num(R.unk.ge15)} of the ${num(R.unk.n)} unrecorded jobs ran 15 minutes or more, about as long as a success. Only ${num(R.unk.lt5)} under 5 minutes look like aborts. They are mostly finished prints whose result was never stored, so today's 92.3% describes 78% of jobs.`, options: { breakLine: true } },
  { text: "Action items (firmware, cloud and data engineering; about 2–4 weeks)", options: { bold: true, color: C.text1, fontSize: 16, breakLine: true } },
  { text: "Trace every path that writes a null outcome: cancel, offline, cloud sync, firmware version", options: { bullet: true, breakLine: true } },
  { text: "The printer screen already asks “How did your print come out?”. Make sure every job reaches that prompt and its answer is stored", options: { bullet: true, breakLine: true } },
  { text: "Backfill October where logs allow; report success with unrecorded jobs as their own line", options: { bullet: true, breakLine: true } },
  { text: "Add failure reason codes, so the failures no lever explains can be traced to a cause", options: { bullet: true, breakLine: true } },
  { text: "Set the 5-point goal only on the recovered definition, and agree an unrecorded-rate threshold before any test readout", options: { bullet: true } },
], { x: 5.9, y: 1.7, w: 6.5, h: 4.9, fontSize: 13, paraSpaceAfter: 5 });

// ---------- 13. repeat-failure test ----------
const T = R.test;
s = pres.addSlide({ masterName: "Content", sectionTitle: "Levers and recommendation" });
s.addText("Step 2: test the repeat-failure intervention, sized on printers", { placeholder: "title" });
const tiles = [
  ["Hypothesis", `In-app recovery right after a failed print lifts next-print success from ${pct(fa)} to ${pct(fa + 0.05)} or more. About +0.3 pts of fleet success per test; the lever's ceiling is +${(LV.cascade.pp * 100).toFixed(1)}.`],
  ["Test A · in-app checklist", `Randomise printers 50/50 at their first failure. About ${num(T.n_arm_5pp)} printers per group detects a 5-point lift. This file saw ${num(T.printers_first_fail)} printers with a failure in October, so run until enrolled, not for a fixed 8 weeks.`],
  ["Test B · expert call", `Within the top-10% failure tier: call vs no call after a second failure in a row. About ${num(T.n_arm_10pp)} printers per group detects a 10-point lift. About ${num(T.calls_per_month)} second-in-a-row failures a month: price the calls first.`],
  ["Primary metric", "Successful prints per printer in the 14 days after the first failure, with unrecorded jobs counted, not dropped."],
  ["Guardrails", "Resin use and call cost per treated printer. Not print volume: stopping to change the setup is the behaviour we want."],
  ["Readout rules", "One treatment per group. Stratify by failure tier. Cuts by resin and job size only, never by later failures. No rollout on a borderline win."],
];
tiles.forEach(([h, b], i) => {
  const x = 0.6 + (i % 3) * 4.1, y = 1.5 + Math.floor(i / 3) * 2.65;
  card(s, x, y, 3.85, 2.45, i === 0 ? C.accent1 : C.background2, "test " + h);
  txt(s, h, { x: x + 0.25, y: y + 0.2, w: 3.35, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace, color: i === 0 ? C.background1 : C.accent5 });
  txt(s, b, { x: x + 0.25, y: y + 0.65, w: 3.35, h: 1.7, fontSize: 13, color: i === 0 ? C.background1 : C.text2 });
});

// ---------- 14. engineering-resin support ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Levers and recommendation" });
s.addText("Step 2, in parallel: engineering-resin presets, kits and applications support", { placeholder: "title", fontSize: 28 });
stat(s, 0.6, 1.5, 3.4, pct(rig.succ), `Rigid 10K success, on ${rig.assets} printers; ${pct(rig.after_succ)} when the previous print succeeded`);
stat(s, 0.6, 3.15, 3.4, pct(tou.succ), `Tough 2000 V2 success, the resin with the most failures (${num(tou.known)} jobs)`, C.text1);
stat(s, 0.6, 4.8, 3.4, `+${(LV.resin.pp * 100).toFixed(1)} pts`, `ceiling: risky resins are ${pct(LV._meta.n_risky / LV._meta.N)} of jobs and up to ${num(LV.resin.avoided)} failures a month; realistic +${rl("resin")}`, C.text1);
const rs = [
  ["Validated presets", "Ship tested print settings (supports, orientation, exposure, wait times) as defaults for Rigid 10K, Tough 1000/1500/2000, Rigid 4000 and Silicone 40A. Roll out by printer so it can be measured.", "Materials R&D + print software"],
  ["Starter kits", "Bundle a first engineering-resin order with a fresh tank and a quick-start application guide. Target by resin purchase, not by industry: sector gaps vanish once resin is controlled.", "Product marketing + sales"],
  ["Applications support", "Offer an applications-engineer session on the first engineering-resin jobs. Route a failure on these resins straight into Test B's call, where failures collapse into chains.", "Applications engineering"],
];
rs.forEach(([h, b, o], i) => {
  const x = 4.3 + i * 2.85;
  card(s, x, 1.5, 2.65, 5.2, C.background2, "resin action " + (i + 1));
  s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.75, w: 0.6, h: 0.6, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "resin action number " + (i + 1) });
  txt(s, String(i + 1), { x: x + 0.25, y: 1.75, w: 0.6, h: 0.6, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle" });
  txt(s, h, { x: x + 0.25, y: 2.5, w: 2.2, h: 0.7, fontSize: 16, bold: true, color: C.text1, fontFace: THEME.headFontFace });
  txt(s, b, { x: x + 0.25, y: 3.3, w: 2.2, h: 2.65, fontSize: 13 });
  txt(s, o, { x: x + 0.25, y: 6.0, w: 2.2, h: 0.55, fontSize: 12, bold: true, color: C.accent5 });
});

// ---------- 15. roadmap ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Levers and recommendation" });
s.addText("Sequence: measure, then test, then scale", { placeholder: "title" });
const ph = [
  ["Measure", "Weeks 0–4 (estimate)", ["Trace null outcomes and fix capture", "Store every on-screen outcome answer", "Add failure reason codes", "Redefine the success metric and the 5-point goal"], "Firmware + data engineering", C.accent1],
  ["Test", "From about week 4", ["Test A: in-app recovery checklist", "Test B: expert call in the top failure tier", "Engineering-resin presets, rolled out by printer", "Starter kits on first engineering-resin orders"], "Ops Strategy, product, applications engineering", C.text1],
  ["Scale", "After readout", ["Scale only the treatments that win", `Job-size warnings in print preparation (+${rl("jobsize")})`, `Large-format reliability review once asset data is fixed (+${rl("large_format")})`, "Fold ramp-up into standard onboarding"], "Product, sales, customer success", C.accent2],
];
ph.forEach(([h, when, items, owner, col], i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.5, w: 3.85, h: 0.9, fill: { color: col }, line: { type: "none" }, rectRadius: 0.12, objectName: "phase " + (i + 1) });
  txt(s, [{ text: `${i + 1} · ${h}`, options: { bold: true, fontSize: 20, breakLine: true } }, { text: when, options: { fontSize: 13 } }], { x: x + 0.25, y: 1.58, w: 3.4, h: 0.8, color: C.background1, fontFace: THEME.headFontFace, paraSpaceAfter: 0, valign: "middle" });
  card(s, x, 2.55, 3.85, 3.6, C.background2, "phase detail " + (i + 1));
  txt(s, items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })), { x: x + 0.25, y: 2.8, w: 3.4, h: 2.6, fontSize: 14, paraSpaceAfter: 6 });
  txt(s, "Owner: " + owner, { x: x + 0.25, y: 5.5, w: 3.4, h: 0.55, fontSize: 12, bold: true, color: C.accent5 });
});
txt(s, "Realistic total from levers 1–4: +1.1 to +2.4 pts. A 5-point goal also depends on the recovered signal and on root causes from failure reason codes.", { x: 0.6, y: 6.3, w: 12.1, h: 0.45, fontSize: 13, color: C.accent2, italic: true });

// ---------- 16. close ----------
pres.addSection({ title: "Next steps" });
s = pres.addSlide({ masterName: "Closing dark", sectionTitle: "Next steps" });
s.addText("Decide: fund the measurement fix now, and two tests behind it", { placeholder: "title" });
txt(s, [
  { text: "Limitations to close before scaling", options: { bold: true, color: C.background1, fontSize: 18, breakLine: true } },
  { text: `${pct(R.unknown_rate)} of jobs have no recorded outcome, mostly finished prints: every rate here describes the other 78%`, options: { bullet: true, breakLine: true } },
  { text: `Only ${pct(R.rows_matched / R.rows_print)} of jobs join to the asset table; confirm why ${num(R.assets_in_print - R.assets_matched)} printers are missing before acting on hardware findings`, options: { bullet: true, breakLine: true } },
  { text: "One month of data: no seasonality; the week-3 dip is not a trend", options: { bullet: true, breakLine: true } },
  { text: "No failure reason codes, support, reorder or churn data: we can't yet price the opportunity in revenue", options: { bullet: true, breakLine: true } },
  { text: "All drivers are correlational; only the tests show that intervening changes outcomes", options: { bullet: true } },
], { x: 0.6, y: 2.9, w: 11.8, h: 3.8, fontSize: 16, color: C.accent4, paraSpaceAfter: 8 });


// pptxgenjs writes categories as a one-level multiLvlStrRef and leaves the value cache as "General".
// Some viewers (PowerPoint for web/Mac builds, Keynote, Google Slides) then show 1..n as labels and drop
// the % format. Rewrite as a plain strRef and give the cache a percent format.
async function simplifyCharts(file) {
  const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  for (const name of Object.keys(zip.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    let x = await zip.file(name).async("string");
    x = x.replace(/<c:multiLvlStrRef>([\s\S]*?)<c:multiLvlStrCache>\s*(<c:ptCount[^>]*\/>)\s*<c:lvl>([\s\S]*?)<\/c:lvl>\s*<\/c:multiLvlStrCache>\s*<\/c:multiLvlStrRef>/g,
      (m, f, cnt, pts) => `<c:strRef>${f.trim()}<c:strCache>${cnt}${pts}</c:strCache></c:strRef>`);
    // value cache takes the chart's own data-label format
    const fm = x.match(/<c:dLbls>[\s\S]*?<c:numFmt formatCode="([^"]+)"/);
    const fmt = fm ? fm[1] : /<c:lineChart>/.test(x) ? "0.0%" : "0%";
    x = x.replace(/<c:formatCode>General<\/c:formatCode>/g, `<c:formatCode>${fmt}</c:formatCode>`);
    zip.file(name, x);
  }
  for (const n of Object.keys(zip.files)) if (zip.files[n].dir) delete zip.files[n];
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}

(async () => {
  await pres.writeFile({ fileName: "print_success_diagnostic.pptx" });
  await applyTheme("print_success_diagnostic.pptx", THEME);
  await simplifyCharts("print_success_diagnostic.pptx");
  console.log("wrote print_success_diagnostic.pptx");
})();

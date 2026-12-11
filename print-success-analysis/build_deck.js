// Build print_success_diagnostic.pptx from results.json (run analysis.py first).
// Usage: NODE_PATH=<dir with pptxgenjs> node build_deck.js <path to pptx skill apply_theme.js>
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);
const R = JSON.parse(fs.readFileSync("results.json", "utf8"));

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
const op = Object.fromEntries(R.opportunity.map((o) => [o.scenario, o]));
const rig = R.mat_FLRG1011, tou = R.mat_FLTO2002, rb = R.retry_behaviour;
const eng = R.by_family.find((x) => x.key === "Engineering");
const known = R.n_success + R.n_fail;
const ps = Object.fromEntries(R.by_product_set.map((x) => [x.key, x]));

// ---------- 1. title ----------
pres.addSection({ title: "Summary" });
let s = pres.addSlide({ masterName: "Title", sectionTitle: "Summary" });
s.addText("Failures cluster: one bad print triggers the next", { placeholder: "title" });
s.addText(`October 2026 · ${num(R.rows_print)} SLA print jobs on ${num(R.assets_in_print)} printers\nFor the Chief Revenue Officer and Head of Ops Strategy`, { placeholder: "body" });
s.addImage({ data: img("form4-series.png"), x: 6.0, y: 1.2, w: 7.1, h: 7.1 * 856 / 1334, objectName: "printer lineup",
  altText: "Three resin 3D printers with orange covers, small to large" });
note(s, "Purpose: pick at least one go-to-market play or experiment to raise print success rate. Every number comes from results.json, produced by analysis.py.");

// ---------- 2. exec summary ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Summary" });
s.addText("Fix the moment after a failure, on the printers that fail most", { placeholder: "title" });
[
  [pct(R.success_rate, 1), "fleet print success rate (known outcomes), roughly flat across October"],
  [pct(fa), `next-print success right after a failure, vs ${pct(sa)} after a success`],
  [pct(c10.fail_share), `of failures come from ${pct(c10.top)} of printers (${c10.assets})`],
  [`+${(op.Mid.pp * 100).toFixed(1)} pp`, `mid-case fleet lift if post-failure success reaches ${pct(op.Mid.target)}`],
].forEach(([b, l], i) => stat(s, 0.6 + i * 3.1, 1.45, 2.8, b, l));
const ex3 = [
  ["Failures snowball", `After two failures in a row the next print succeeds ${pct(two)}. ${pct(R.fails_that_follow_fail)} of failures directly follow another failure. Holds with material, size and usage controls (odds ratio ${la.prev_failure.OR.toFixed(1)}).`],
  ["A few printers drive it", `${pct(R.after_fail_in_top10_share)} of post-failure prints happen on the top-10% printers. Engineering resins, very large jobs and L-format printers raise risk. Industry sector does not, once mix is controlled.`],
  ["Test first-failure recovery", `Printer-level randomised test: guided recovery after a failed print, expert outreach after a second. About ${num(op.Mid.avoided)} fewer failures a month (mid case). Readout in about ${ex.weeks} weeks.`],
];
ex3.forEach(([h, b], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 3.55, 3.85, 3.15, i === 2 ? C.accent1 : C.background2, "summary card " + (i + 1));
  txt(s, h, { x: x + 0.3, y: 3.8, w: 3.25, h: 0.5, fontSize: 18, bold: true, color: i === 2 ? C.background1 : C.text1, fontFace: THEME.headFontFace });
  txt(s, b, { x: x + 0.3, y: 4.4, w: 3.25, h: 2.2, fontSize: 14, color: i === 2 ? C.background1 : C.text2 });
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
s.addText("The data is usable, with three caveats that bound the conclusions", { placeholder: "title" });
const hdr = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk1 } } });
const flag = (t) => ({ text: t, options: { bold: true, color: H.accent5 } });
const rows = [
  [hdr("Check"), hdr("Result"), hdr("Impact")],
  ["Row grain", `Print table: 1 row = 1 job (${num(R.rows_print)}). Asset table: 1 row = 1 printer (${num(R.rows_asset)}, all SLA, all US)`, "OK"],
  ["Reconciliation", `${num(R.n_success)} success + ${num(R.n_fail)} failure + ${num(R.n_unknown)} unknown = ${num(R.rows_print)}; no duplicate jobs`, "OK"],
  ["Unknown outcomes", `${pct(R.unknown_rate)} of jobs have no outcome; many run under 15 minutes (likely cancels)`, flag(`Worst case if all were failures: ${pct(R.worst_case_success, 1)}`)],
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
s.addText("Rigid 10K and Tough resins trail the fleet", { placeholder: "title" });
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

// ---------- 11. opportunity ----------
pres.addSection({ title: "Opportunity and recommendation" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Opportunity and recommendation" });
s.addText("Better recovery after a failure is worth up to +1.3 pp fleet success", { placeholder: "title" });
stat(s, 0.6, 1.5, 3.6, num(op.Mid.avoided), "fewer failed prints a month (mid case)");
stat(s, 0.6, 3.15, 3.6, num(op.Mid.hours), `printer-hours a month recovered (${num(op.Mid.ml / 1000)} L planned resin)`, C.text1);
stat(s, 0.6, 4.8, 3.6, pct(op.Mid.new_rate, 1), `fleet success, up from ${pct(R.success_rate, 1)}`, C.text1);
const opRows = [[hdr("Scenario"), hdr("Post-failure success"), hdr("Failures avoided / mo"), hdr("Fleet success"), hdr("Printer-hours / mo")]].concat(
  R.opportunity.map((o) => [o.scenario, `${pct(fa)} → ${pct(o.target)}`, num(o.avoided), `+${(o.pp * 100).toFixed(1)} pp → ${pct(o.new_rate, 1)}`, num(o.hours)]));
s.addTable(opRows, { x: 4.6, y: 1.5, w: 8.1, colW: [1.3, 1.9, 1.7, 1.9, 1.3], fontSize: 13, color: H.dk2, fontFace: "Calibri", border: { type: "solid", color: "D9D6D0", pt: 0.75 }, rowH: 0.5, valign: "middle", margin: 0.08 });
txt(s, [
  { text: "Assumptions", options: { bold: true, color: C.text1, breakLine: true } },
  { text: `Base: ${num(R.after_fail_n)} known-outcome prints a month follow a failure. Mid target (72%) is roughly what users who changed the job achieved; High (80%) approaches the worst printers' rate after a success. A failed job averages ${R.fail_hours_per.toFixed(1)} printer-hours and ${Math.round(R.fail_ml_per)} ml planned resin, which overstates real use since jobs stop early. Sampled printers only. Knock-on gains from stopping a second failure are not counted. No revenue or resin price data, so no dollar figure.` },
], { x: 4.6, y: 3.9, w: 8.1, h: 2.8, fontSize: 13 });

// ---------- 12. experiment ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Opportunity and recommendation" });
s.addText("Recommendation: run a first-failure recovery experiment", { placeholder: "title" });
const tiles = [
  ["Hypothesis", `Guided recovery right after a failed print, plus expert help after a second, lifts next-print success from ${pct(fa)} to ${pct(fa + ex.mde)} or more.`],
  ["Design", "Randomise 50/50 at printer level, triggered by the first failure. Treatment: in-app or email checklist tuned to resin and job, plus an applications-engineer or customer success call after a 2nd consecutive failure. Control: business as usual."],
  ["Primary metric", "Success of the next known-outcome print after the trigger. Secondary: failures per printer over 14 days, time to next success."],
  ["Guardrails", "Prints per printer over 14 days must not fall. Unknown-outcome rate must not rise. Watch resin reorders and support cost per treated printer."],
  ["Size and duration", `${num(ex.n_per_arm)} events per arm for a +5 pp effect (α 0.05, power 0.8); ${num(ex.n_per_arm_deff)} with a 1.5× design effect. About ${num(ex.events_per_month)} events a month across ${num(ex.assets_with_events)} printers: ~${ex.weeks} weeks.`],
  ["Pre-registered cuts", "Engineering vs general resins, jobs over 207 ml, L-format vs standard printers, first vs repeat failure. These aim the scaled rollout."],
];
tiles.forEach(([h, b], i) => {
  const x = 0.6 + (i % 3) * 4.1, y = 1.5 + Math.floor(i / 3) * 2.65;
  card(s, x, y, 3.85, 2.45, i === 0 ? C.accent1 : C.background2, "experiment " + h);
  txt(s, h, { x: x + 0.25, y: y + 0.2, w: 3.35, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace, color: i === 0 ? C.background1 : C.accent5 });
  txt(s, b, { x: x + 0.25, y: y + 0.65, w: 3.35, h: 1.7, fontSize: 13, color: i === 0 ? C.background1 : C.text2 });
});

// ---------- 13. GTM plays ----------
s = pres.addSlide({ masterName: "Content", sectionTitle: "Opportunity and recommendation" });
s.addText("Three go-to-market plays to prepare alongside the test", { placeholder: "title" });
const plays = [
  ["At-risk printer queue", `Flag printers with 2+ consecutive failures, or a rolling failure rate above 20%, to customer success weekly. Today that is roughly the top 10% of printers, which produce ${pct(c10.fail_share)} of failures and are likely churn and NPS risk.`, "Owner: customer success"],
  ["Engineering-resin onboarding", `Bundle a first-print session or application guide with Rigid 10K and Tough 2000 orders. Aimed at Manufacturing and Medical Device accounts and the first-use dip (${pct(R.first_on_material.first)} vs ${pct(R.first_on_material.repeat)}).`, "Owner: sales enablement"],
  ["L-format readiness", "Use Form 4L and 4BL sales to pre-qualify job size and resin and set expectations. Route large engineering-resin jobs on these printers into the recovery flow first.", "Owner: sales + product"],
];
plays.forEach(([h, b, o], i) => {
  const x = 0.6 + i * 4.1;
  card(s, x, 1.5, 3.85, 4.6, C.background2, "play " + (i + 1));
  s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 1.8, w: 0.7, h: 0.7, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "play number " + (i + 1) });
  txt(s, String(i + 1), { x: x + 0.3, y: 1.8, w: 0.7, h: 0.7, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle" });
  txt(s, h, { x: x + 0.3, y: 2.7, w: 3.25, h: 0.7, fontSize: 18, bold: true, color: C.text1, fontFace: THEME.headFontFace });
  txt(s, b, { x: x + 0.3, y: 3.5, w: 3.25, h: 2.0, fontSize: 14 });
  txt(s, o, { x: x + 0.3, y: 5.6, w: 3.25, h: 0.35, fontSize: 12, bold: true, color: C.accent5 });
});
txt(s, "Ops Strategy owns test design and readout; product owns the in-app trigger. Scale the plays only if the test wins.", { x: 0.6, y: 6.3, w: 12.1, h: 0.45, fontSize: 13, color: C.accent2, italic: true });

// ---------- 14. limits / close ----------
pres.addSection({ title: "Next steps" });
s = pres.addSlide({ masterName: "Closing dark", sectionTitle: "Next steps" });
s.addText("Decide: fund the 8-week recovery test", { placeholder: "title" });
txt(s, [
  { text: "Limitations to close before scaling", options: { bold: true, color: C.background1, fontSize: 18, breakLine: true } },
  { text: "One month of data: no seasonality; the week-3 dip is not a trend", options: { bullet: true, breakLine: true } },
  { text: `Only ${pct(R.rows_matched / R.rows_print)} of jobs join to the asset table; confirm why ${num(R.assets_in_print - R.assets_matched)} printers are missing`, options: { bullet: true, breakLine: true } },
  { text: `${pct(R.unknown_rate)} unknown outcomes: ask engineering what writes a null result (cancel, offline, firmware)`, options: { bullet: true, breakLine: true } },
  { text: "Join failure reason codes, tank and resin age, print settings, support tickets and revenue to target fixes and price the opportunity", options: { bullet: true, breakLine: true } },
  { text: "All drivers are correlational; only the experiment shows that intervening changes outcomes", options: { bullet: true } },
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
    const pctFmt = /<c:lineChart>/.test(x) ? "0.0%" : "0%";
    x = x.replace(/<c:formatCode>General<\/c:formatCode>/g, `<c:formatCode>${pctFmt}</c:formatCode>`);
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

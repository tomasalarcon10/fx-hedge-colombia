// app/port.js against src/port.py, then the built page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const P = require(path.join(root, "app/port.js"));
const C = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity.json"), "utf8"));
const A = JSON.parse(fs.readFileSync(path.join(root, "outputs/app_data.json"), "utf8"));
const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json"), "utf8"));
let wd = 0, gap = 0;
for (const c of C.cases) {
  const msk = A.vix.map(v => c.regime === "all" || (c.regime === "panic" ? v >= A.vix_panic : v < A.vix_panic));
  const idx = c.sel.map(k => A.keys.indexOf(k)), Rs = A.R.filter((_, i) => msk[i]).map(r => idx.map(j => r[j]));
  const S = P.cov(Rs).map(q => q.map(z => z * 252)), [w, v] = P.minvarLong(S), wu = P.minvarUnc(S);
  w.forEach((x, j) => wd += Math.abs(x - c.w[j]) > 1e-9);
  gap = Math.max(gap, Math.abs(Math.sqrt(v) - c.vol) / c.vol, ...wu.map((x, j) => Math.abs(x - c.wu[j])));
  const usd = A.R.filter((_, i) => msk[i]).map(r => r[A.keys.indexOf("usd")]), x0 = A.R.filter((_, i) => msk[i]).map(r => r[idx[0]]);
  const t = P.joint(usd, x0); t.forEach((r, i) => r.forEach((p, j) => gap = Math.max(gap, Math.abs(p - c.joint[i][j]))));
  const rc = P.rolling(A.R.map(r => r[A.keys.indexOf("usd")]), A.R.map(r => r[idx[0]]), A.roll);
  gap = Math.max(gap, Math.abs(rc[rc.length - 1] - c.corr_last));
}
console.log(`port parity: ${C.cases.length} cases, ${wd} weight differences, max gap ${gap.toExponential(1)}`);
(async () => {
  const { chromium } = require("playwright");
  const b = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await b.newPage({ viewport: { width: 1450, height: 950 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/fx_hedge.html"));
  await p.waitForTimeout(3500);
  const shown = await p.evaluate(() => document.getElementById("k_vol").textContent);
  const want = `${(M.minvar.all.vol_long_only_4 * 100).toFixed(1)}% a year at the minimum`;
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT, fullPage: true });
  console.log(`browser: "${shown}" (python "${want}"); ${errs.length} page errors`);
  await b.close();
  const ok = wd === 0 && gap < 1e-9 && shown === want && errs.length === 0;
  console.log(ok ? "PASS" : "FAIL"); process.exit(ok ? 0 : 1);
})();

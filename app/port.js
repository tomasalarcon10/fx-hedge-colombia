// Browser twin of src/port.py.
const PORT = (() => {
  const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
  function cov(R) {
    const n = R.length, k = R[0].length, mu = [];
    for (let j = 0; j < k; j++) { let s = 0; for (let i = 0; i < n; i++) s += R[i][j]; mu.push(s / n); }
    const S = Array.from({ length: k }, () => new Array(k).fill(0));
    for (let i = 0; i < n; i++) for (let a = 0; a < k; a++) for (let b = a; b < k; b++) S[a][b] += (R[i][a] - mu[a]) * (R[i][b] - mu[b]);
    for (let a = 0; a < k; a++) for (let b = a; b < k; b++) { S[a][b] /= n - 1; S[b][a] = S[a][b]; }
    return S;
  }
  const corr = S => S.map((r, i) => r.map((v, j) => v / Math.sqrt(S[i][i] * S[j][j])));
  function pearson(a, b) {
    const ma = mean(a), mb = mean(b); let sab = 0, saa = 0, sbb = 0;
    for (let i = 0; i < a.length; i++) { const x = a[i] - ma, y = b[i] - mb; sab += x * y; saa += x * x; sbb += y * y; }
    return sab / Math.sqrt(saa * sbb);
  }
  function rolling(a, b, w) { const out = new Array(a.length).fill(null); for (let t = w; t <= a.length; t++) out[t - 1] = pearson(a.slice(t - w, t), b.slice(t - w, t)); return out; }
  function percentileInc(x, q) { const s = [...x].sort((p, r) => p - r), h = (s.length - 1) * q, lo = Math.floor(h); return s[lo] + (h - lo) * ((s[Math.min(lo + 1, s.length - 1)]) - s[lo]); }
  function codes(x) { const lo = percentileInc(x, 1 / 3), hi = percentileInc(x, 2 / 3); return x.map(v => v <= lo ? 0 : v <= hi ? 1 : 2); }
  function joint(a, b) {
    const ca = codes(a), cb = codes(b), t = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    ca.forEach((i, k) => t[i][cb[k]] += 1 / a.length);
    return t;
  }
  function chi2(t, n) { let x = 0; const ra = t.map(r => r[0] + r[1] + r[2]), cb = [0, 1, 2].map(j => t[0][j] + t[1][j] + t[2][j]);
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { const e = ra[i] * cb[j]; x += (t[i][j] - e) ** 2 / e; } x *= n; return [x, Math.exp(-x / 2) * (1 + x / 2)]; }
  function solve(A, b) {
    const n = b.length, M = A.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r; [M[c], M[p]] = [M[p], M[c]];
      for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c] / M[c][c]; for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; } }
    return M.map((r, i) => r[n] / r[i]);
  }
  function minvarUnc(S) { const x = solve(S, S.map(() => 1)), s = x.reduce((a, b) => a + b, 0); return x.map(v => v / s); }
  const quad = (w, S) => { let v = 0; for (let i = 0; i < w.length; i++) for (let j = 0; j < w.length; j++) v += w[i] * S[i][j] * w[j]; return v; };
  function* grid(k, m) { if (k === 1) { yield [m]; return; } for (let c = 0; c <= m; c++) for (const rest of grid(k - 1, m - c)) yield [c, ...rest]; }
  function minvarLong(S, step = 0.01) {
    const m = Math.round(1 / step); let best = Infinity, bw = null;
    for (const c of grid(S.length, m)) { const w = c.map(v => v / m), v = quad(w, S); if (v < best - 1e-18) { best = v; bw = w; } }
    return [bw, best];
  }
  function frontier(S, mu, step = 0.01, bins = 40) {
    const m = Math.round(1 / step), W = [], V = [], M = [];
    for (const c of grid(S.length, m)) { const w = c.map(v => v / m); W.push(w); V.push(quad(w, S)); M.push(w.reduce((s, x, i) => s + x * mu[i], 0)); }
    let lo = Infinity, hi = -Infinity; for (const v of M) { if (v < lo) lo = v; if (v > hi) hi = v; } const pts = [];
    for (let b = 0; b < bins; b++) { const a = lo + (hi - lo) * b / bins, z = lo + (hi - lo) * (b + 1) / bins; let bi = -1;
      for (let i = 0; i < W.length; i++) if (M[i] >= a && M[i] <= z && (bi < 0 || V[i] < V[bi])) bi = i;
      if (bi >= 0) pts.push([M[bi], Math.sqrt(V[bi]), W[bi]]); }
    return pts;
  }
  const hedge = (sl, su, c) => (sl * sl - c) / (sl * sl + su * su - 2 * c);
  return { cov, corr, pearson, rolling, joint, chi2, minvarUnc, minvarLong, frontier, hedge, quad, percentileInc };
})();
if (typeof module !== "undefined") module.exports = PORT;

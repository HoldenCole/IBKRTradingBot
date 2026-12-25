// What the plan says to do, from the signal file, the S&P 500's price and the account. Pure functions: no network, no page.
// Rules: PLAN_2027.md. Order arithmetic follows src/portfolio/order_calc.py. Tested by tests/test_dashboard.py.
(function (root) {
  const SHUT = new Set(['2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']);
  const EARLY = new Set(['2026-12-24', '2027-11-26']);
  const HOLD = 252, BAND = 0.05, BUFFER = 0.005, WINDOW = 20;
  const day = (s, n) => { const d = new Date(s + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const dow = s => new Date(s + 'T12:00:00Z').getUTCDay();
  const trading = s => dow(s) > 0 && dow(s) < 6 && !SHUT.has(s);
  const nextDay = s => { do s = day(s, 1); while (!trading(s)); return s; };
  const lastDay = s => { do s = day(s, -1); while (!trading(s)); return s; };
  const friday = s => day(s, (12 - dow(s)) % 7);
  const sum = a => a.reduce((x, y) => x + y, 0);

  function clock(ms) {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(ms)).map(x => [x.type, x.value]));
    const date = `${p.year}-${p.month}-${p.day}`, min = +p.hour * 60 + +p.minute, end = EARLY.has(date) ? 780 : 960, open = trading(date);
    return { date, min, open: open && min >= 570 && min < end, check: open && min >= end - WINDOW && min < end, before: open && min < 570, after: open && min >= end, end, trading: open };
  }

  // closes: finished sessions only. live: {price, ms} or null.
  function signals(state, bars, live, c) {
    const done = state.spx.daily.map(x => x.slice()), last0 = done[done.length - 1][0], finished = c.after && c.min >= c.end + 5;
    for (const [d, v] of bars) if (d > done[done.length - 1][0] && trading(d) && (d < c.date || (d === c.date && finished))) done.push([d, v]);
    const need = finished ? c.date : lastDay(c.date), last = done[done.length - 1], fresh = last[0] >= need, weeks = new Map(state.spx.weekly);
    for (const [d, v] of done) weeks.set(friday(d), v);
    const mean200 = a => sum(a.slice(-200)) / 200;
    const lineAt = (d, v) => { const f = friday(d), w = [...weeks].filter(([k]) => k < f).sort((a, b) => a[0] < b[0] ? -1 : 1).map(x => x[1]); return mean200([...w.slice(-199), v]); };
    const v = done.map(x => x[1]); let since = state.spx.sessions_since_touch ?? Infinity, touch = state.spx.last_touch;
    for (const [d, x] of done) if (d > last0) { if (x <= lineAt(d, x)) { since = 0; touch = d; } else since += 1; }
    let under = 0; for (let i = v.length - 1; i >= 199 && v[i] < sum(v.slice(i - 199, i + 1)) / 200; i--) under++;
    const at = (d, x, prior) => { const avg = mean200([...prior, x]), line = lineAt(d, x); return { price: x, avg, line, above: x >= avg, gap: x / avg - 1, toLine: line / x - 1 }; };
    const close = { ...at(last[0], last[1], v.slice(0, -1)), date: last[0] }, isNow = live && c.open && clock(live.ms).date === c.date;
    const now = isNow && fresh ? { ...at(c.date, live.price, v), age: Math.max(0, Math.round((live.now - live.ms) / 60000)) } : null;
    return { close, now, fresh, need, under, warning: under >= 20, since, touch, tier: since < HOLD ? 'AGG' : 'HALF' };
  }

  // Dollar deltas as in order_calc.build_orders, then whole shares.
  function orders(weights, equity, held, cash, prices) {
    equity *= 1 - BUFFER; const out = [];
    for (const t of new Set([...Object.keys(weights), ...Object.keys(held)])) {
      const w = weights[t] || 0, target = w * equity, h = held[t] || { qty: 0, value: 0 }, delta = target - h.value;
      let act = delta > 0 ? 'Buy' : delta < 0 ? 'Sell' : 'Hold'; if (act === 'Sell' && -delta < BAND * equity && w > 0) act = 'Hold';
      out.push({ t, w, target, have: h.value, qty: h.qty, delta, act, price: prices[t] ?? (h.qty ? h.value / h.qty : null) });
    }
    const short = sum(out.filter(o => o.act !== 'Hold').map(o => o.delta)) - Math.max(equity - sum(Object.values(held).map(h => h.value)), 0);
    if (short > 0.01 * equity) for (const o of out) if (o.act === 'Hold' && o.delta < 0) o.act = 'Sell';
    for (const o of out) o.shares = o.act === 'Hold' ? 0 : o.price == null ? null : o.act === 'Buy' ? Math.floor(o.delta / o.price + 1e-9) : o.w === 0 ? o.qty : Math.min(o.qty, Math.round(-o.delta / o.price));
    const priced = out.every(o => o.shares !== null);
    if (priced) {                                             // rounding must never spend more than there is
      const left = () => cash + sum(out.map(o => o.shares * (o.price || 0) * (o.act === 'Sell' ? 1 : -1)));
      while (left() < 0) { const b = out.filter(o => o.act === 'Buy' && o.shares > 0).sort((a, z) => z.shares * z.price - a.shares * a.price)[0]; if (!b) break; b.shares--; }
    }
    const rank = o => o.act === 'Sell' ? 0 : o.act === 'Buy' ? 1 : 2;
    return { priced, list: out.filter(o => o.shares !== 0).sort((a, b) => rank(a) - rank(b) || Math.abs(b.delta) - Math.abs(a.delta)) };
  }

  const gap = (a, b) => sum([...new Set([...Object.keys(a), ...Object.keys(b)])].map(t => Math.abs((a[t] || 0) - (b[t] || 0))));
  // Is the account already in this book, give or take price moves? Compared with every other book it could have come from.
  // A slice too small for one whole share does not count as missing.
  function settled(target, held, equity, others, prices) {
    const w = Object.fromEntries(Object.entries(held).map(([t, h]) => [t, h.value / equity])), d = gap(w, target);
    if (Object.entries(target).some(([t, x]) => x >= 0.02 && !(w[t] > 0) && !(x * equity * (1 - BUFFER) < prices[t])) || Object.entries(w).some(([t, x]) => x > 0.01 && !target[t])) return false;
    return others.every(b => gap(b, target) < 1e-6 || gap(w, b) >= d);
  }

  function decide(state, sig, acct, prices, c) {
    const month = c.date.slice(0, 7), started = c.date >= state.start, book = state.now.month === month ? state.now : null, r = { started, check: nextCheck(c) };
    const pick = (m, above) => m.books[sig.tier][above ? 'above' : 'below'];
    if (!sig.fresh) return { ...r, kind: 'problem', why: 'prices' };
    const inWindow = c.check && sig.now, above = inWindow ? sig.now.above : sig.close.above;
    r.above = above; r.flip = !!sig.now && !c.check && sig.now.above !== sig.close.above;
    if (!started) { const m = book && month === state.start.slice(0, 7) ? book : state.next; r.kind = 'cash'; r.month = m; r.final = m === book; r.target = pick(m, above); }
    else if (!book) return { ...r, kind: 'problem', why: 'month' };
    else {
      if (c.check && !sig.now) return { ...r, kind: 'problem', why: 'live' };
      if (c.check && sig.now.age > 20) return { ...r, kind: 'problem', why: 'delayed', age: sig.now.age };
      r.month = book; r.final = true; r.target = pick(book, above);
    }
    if (!acct) { r.kind = r.kind || 'noaccount'; return r; }
    const equity = acct.equity - sum(Object.values(acct.other).map(h => h.value)), o = orders(r.target, equity, acct.held, acct.cash, prices); r.orders = o.list; r.priced = o.priced; r.equity = equity;
    if (r.kind === 'cash') return r;
    const books = [state.now, state.previous].filter(Boolean).flatMap(m => Object.values(m.books).flatMap(b => [b.above, b.below]));
    r.kind = settled(r.target, acct.held, equity, books, prices) || !r.orders.length && r.priced ? 'nothing' : c.check ? 'now' : c.trading && !c.after ? 'today' : 'next';
    return r;
  }

  function nextCheck(c) { const d = c.trading && c.min < c.end ? c.date : nextDay(c.date), e = EARLY.has(d) ? 780 : 960; return { date: d, min: e - WINDOW }; }
  function monthEnd(date) { let d = day(date.slice(0, 7) + '-28', 4).slice(0, 8) + '01'; return lastDay(d); }
  root.Plan = { clock, signals, orders, settled, decide, monthEnd, nextDay, lastDay, trading, friday };
})(typeof module === 'object' ? module.exports : window);

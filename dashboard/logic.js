// What the plan says to do, from the signal file, the S&P 500's price and the account. Pure functions: no network, no page.
// Rules: PLAN_2027.md. Order arithmetic follows src/portfolio/order_calc.py. Tested by tests/test_dashboard.py.
(function (root) {
  const SHUT = new Set(['2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']);
  const EARLY = new Set(['2026-12-24', '2027-11-26']);
  const HOLD = 252, BAND = 0.05, RESERVE = 0.001, IDLE = 0.01, TINY = 0.0025, LOAN = 0.2, LOW = 0.17, HIGH = 0.25, WINDOW = 20;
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

  // Dollar orders with the sell band of order_calc.build_orders. Buys are then scaled to the cash there really is, so the
  // account ends fully invested and borrows nothing beyond loan x equity; buys under a quarter of a percent are dropped and
  // their money shared out.
  function orders(weights, equity, held, cash, topup, loan = 0) {
    const goal = equity * (1 + loan - RESERVE), have = cash + equity * (loan - RESERVE), out = [];
    for (const t of new Set([...Object.keys(weights), ...Object.keys(held)])) {
      const w = weights[t] || 0, h = held[t] || { qty: 0, value: 0 }, delta = w * goal - h.value;
      let act = delta > 0 ? 'Buy' : delta < 0 ? 'Sell' : 'Hold'; if (act === 'Sell' && (topup || -delta < BAND * goal && w > 0)) act = 'Hold';
      out.push({ t, w, qty: h.qty, value: h.value, delta, act });
    }
    const total = a => sum(out.filter(o => o.act === a).map(o => Math.abs(o.delta)));
    if (!topup && total('Buy') - total('Sell') - have > 0.01 * goal) for (const o of out) if (o.act === 'Hold' && o.delta < 0) o.act = 'Sell';
    for (const o of out) { o.all = o.act === 'Sell' && o.w === 0; o.usd = o.act === 'Sell' ? o.all ? o.value : Math.round(-o.delta) : 0; }
    const money = Math.max(0, have + sum(out.map(o => o.usd)));
    let buys = out.filter(o => o.act === 'Buy'); const big = buys.filter(o => o.delta * Math.min(1, money / total('Buy')) >= TINY * goal); if (big.length) buys = big;
    const want = sum(buys.map(o => o.delta)); for (const o of buys) o.usd = Math.floor(o.delta * money / want + 1e-6);
    return out.filter(o => o.usd > 0).sort((a, b) => (a.act === 'Buy') - (b.act === 'Buy') || b.usd - a.usd);
  }

  const gap = (a, b) => sum([...new Set([...Object.keys(a), ...Object.keys(b)])].map(t => Math.abs((a[t] || 0) - (b[t] || 0))));
  // Is the account already in this book, give or take price moves? Compared with every other book it could have come from.
  function settled(target, held, size, others) {
    const w = Object.fromEntries(Object.entries(held).map(([t, h]) => [t, h.value / size])), d = gap(w, target);
    if (Object.entries(target).some(([t, x]) => x >= 0.02 && !(w[t] > 0)) || Object.entries(w).some(([t, x]) => x > 0.01 && !target[t])) return false;
    return others.every(b => gap(b, target) < 1e-6 || gap(w, b) >= d);
  }

  function decide(state, sig, acct, c) {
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
    const equity = acct.equity - sum(Object.values(acct.other).map(h => h.value)), loan = sig.tier === 'AGG' ? LOAN : 0, idle = acct.cash / equity + loan; r.equity = equity; r.loan = loan; r.owed = Math.max(0, -acct.cash);
    if (r.kind === 'cash') { r.orders = orders(r.target, equity, acct.held, acct.cash, false, loan); return r; }
    const books = [state.now, state.previous].filter(Boolean).flatMap(m => Object.values(m.books).flatMap(b => [b.above, b.below]));
    // Already in the right book: only spare cash (a deposit, or a buy still to do) is a trade, and too large a loan always is.
    // The loan of the 200-week window is reset to 20% when it leaves 17 to 25% of equity (entry 172).
    const low = loan ? loan - LOW : IDLE, high = loan ? HIGH - loan : IDLE; r.topup = settled(r.target, acct.held, equity * (1 + loan), books) && idle >= -high;
    r.orders = r.topup && idle <= low ? [] : orders(r.target, equity, acct.held, acct.cash, r.topup, loan);
    r.kind = !r.orders.length ? 'nothing' : c.check ? 'now' : c.trading && !c.after ? 'today' : 'next';
    return r;
  }

  function nextCheck(c) { const d = c.trading && c.min < c.end ? c.date : nextDay(c.date), e = EARLY.has(d) ? 780 : 960; return { date: d, min: e - WINDOW }; }
  function monthEnd(date) { let d = day(date.slice(0, 7) + '-28', 4).slice(0, 8) + '01'; return lastDay(d); }
  root.Plan = { clock, signals, orders, settled, decide, monthEnd, nextDay, lastDay, trading, friday };
})(typeof module === 'object' ? module.exports : window);

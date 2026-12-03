/* Small D3 chart kit for the study guide. Every chart animates in and has a hover tooltip. */
const C = {
  red: "#DB0007", ink: "#1B1A17", gold: "#B08D3C", grey: "#B9B2A3", sky: "#6CABDD", muted: "#6E695E",
  team: { ARS: "#DB0007", MCI: "#6CABDD", MUN: "#1B1A17", AVL: "#B08D3C", LIV: "#8C8577", BOU: "#C9B79C" },
};
const NAME = (d, code) => (d.teams[code] && d.teams[code].name) || code;

function svgFor(el, w, h) {
  el.innerHTML = "";
  return d3.select(el).append("svg").attr("viewBox", `0 0 ${w} ${h}`).attr("role", "img");
}
function onVisible(el, fn) {
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.disconnect(); fn(); } }), { threshold: 0.25 });
  io.observe(el);
}
function legend(el, items) {
  const div = document.createElement("div");
  div.className = "legend";
  div.innerHTML = items.map(([c, t]) => `<span><i style="background:${c}"></i>${t}</span>`).join("");
  el.prepend(div);
}

/* ---- running points race (mirrors Power BI page 1 + its bookmarks) ---- */
function raceChart(el, data, teams) {
  const W = 760, H = 420, m = { t: 16, r: 70, b: 36, l: 40 };
  const svg = svgFor(el, W, H);
  const x = d3.scaleLinear([1, 38], [m.l, W - m.r]);
  const y = d3.scaleLinear([0, 90], [H - m.b, m.t]);
  svg.append("g").attr("class", "grid").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(9).tickSize(-(W - m.l - m.r)).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(19));
  svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(9));
  svg.append("text").attr("x", W - m.r).attr("y", H - 4).attr("text-anchor", "end").attr("class", "axis").style("font", "600 11px Inter").style("fill", C.muted).text("Matchweek (game number) →");
  // MW33 marker
  svg.append("line").attr("x1", x(33)).attr("x2", x(33)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", C.red).attr("stroke-dasharray", "3 4").attr("opacity", .5);
  svg.append("text").attr("x", x(33) - 6).attr("y", m.t + 10).attr("text-anchor", "end").style("font", "600 11px Inter").style("fill", C.red).text("MW 33: City go top for one week");
  const ln = d3.line().x((d, i) => x(i + 1)).y(d => y(d)).curve(d3.curveMonotoneX);
  const g = svg.append("g");
  const draw = (sel) => {
    g.selectAll("*").remove();
    sel.forEach(code => {
      const pts = data.race.points[code];
      const p = g.append("path").datum(pts).attr("fill", "none").attr("stroke", C.team[code]).attr("stroke-width", code === "ARS" ? 4 : 2.5)
        .attr("d", ln).attr("opacity", code === "ARS" ? 1 : .85);
      const L = p.node().getTotalLength();
      p.attr("stroke-dasharray", L).attr("stroke-dashoffset", L).transition().duration(1800).ease(d3.easeCubicOut).attr("stroke-dashoffset", 0);
      g.append("text").attr("x", x(38) + 6).attr("y", y(pts[37]) + 4).style("font", "700 12px Inter").style("fill", C.team[code])
        .text(`${NAME(data, code)} ${pts[37]}`).attr("opacity", 0).transition().delay(1500).attr("opacity", 1);
    });
  };
  draw(teams);
  // hover crosshair
  const hl = svg.append("line").attr("y1", m.t).attr("y2", H - m.b).attr("stroke", C.ink).attr("opacity", 0);
  svg.append("rect").attr("x", m.l).attr("y", m.t).attr("width", W - m.l - m.r).attr("height", H - m.t - m.b).attr("fill", "transparent")
    .on("mousemove", (ev) => {
      const [mx] = d3.pointer(ev); const mw = Math.max(1, Math.min(38, Math.round(x.invert(mx))));
      hl.attr("x1", x(mw)).attr("x2", x(mw)).attr("opacity", .25);
      const r = data.race.arsenal_results[mw - 1];
      const rows = el._teams.map(c => `${NAME(data, c)}: <b>${data.race.points[c][mw - 1]}</b>`).join("<br>");
      TIP.show(`<b>Matchweek ${mw}</b><br>${rows}<br><span style="opacity:.75">Arsenal ${r.venue === "Home" ? "vs" : "at"} ${NAME(data, r.opp)} ${r.gf}-${r.ga} · position ${data.race.arsenal_position[mw - 1]}</span>`, ev);
    })
    .on("mouseleave", () => { hl.attr("opacity", 0); TIP.hide(); });
  el._teams = teams;
  el._draw = (t) => { el._teams = t; draw(t); };
}

/* ---- Arsenal league position, inverted step chart ---- */
function positionChart(el, data) {
  const W = 760, H = 220, m = { t: 14, r: 20, b: 30, l: 40 };
  const svg = svgFor(el, W, H);
  const pos = data.race.arsenal_position;
  const x = d3.scaleLinear([1, 38], [m.l, W - m.r]);
  const y = d3.scaleLinear([1, 7], [m.t, H - m.b]);
  svg.append("rect").attr("x", m.l).attr("y", y(1) - 8).attr("width", W - m.l - m.r).attr("height", 16).attr("fill", "#fbe3e1");
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(19));
  svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6).tickFormat(d => d + (d === 1 ? "st" : d === 2 ? "nd" : d === 3 ? "rd" : "th")));
  const p = svg.append("path").datum(pos).attr("fill", "none").attr("stroke", C.red).attr("stroke-width", 3)
    .attr("d", d3.line().x((d, i) => x(i + 1)).y(d => y(d)).curve(d3.curveStepAfter));
  const L = p.node().getTotalLength();
  p.attr("stroke-dasharray", L).attr("stroke-dashoffset", L).transition().duration(1600).attr("stroke-dashoffset", 0);
  svg.selectAll("circle").data(pos).join("circle").attr("cx", (d, i) => x(i + 1)).attr("cy", d => y(d)).attr("r", 4.5)
    .attr("fill", d => d === 1 ? C.red : C.ink).attr("stroke", "#fff").attr("stroke-width", 1.5)
    .on("mousemove", (ev, d) => { const i = pos.indexOf(d); }).on("mouseenter", function (ev, d) {
      const i = d3.select(this).datum && [...this.parentNode.querySelectorAll("circle")].indexOf(this);
      const r = data.race.arsenal_results[i];
      TIP.show(`<b>MW ${i + 1}: ${d === 1 ? "1st" : d + "th"}</b><br>${r.venue === "Home" ? "vs" : "at"} ${NAME(data, r.opp)} ${r.gf}-${r.ga} (${r.res})`, ev);
    }).on("mouseleave", () => TIP.hide());
}

/* ---- horizontal bar chart ---- */
function hbar(el, rows, { value, label, highlight = "ARS", fmt = d3.format("d"), ascending = false, colorFn, max } = {}) {
  rows = rows.slice().sort((a, b) => ascending ? value(a) - value(b) : value(b) - value(a));
  const W = 520, rowH = 22, m = { t: 6, r: 40, b: 6, l: 110 }, H = m.t + m.b + rows.length * rowH;
  const svg = svgFor(el, W, H);
  const x = d3.scaleLinear([Math.min(0, d3.min(rows, value)), max || d3.max(rows, value)], [m.l, W - m.r]);
  const g = svg.selectAll("g.r").data(rows).join("g").attr("class", "r").attr("transform", (d, i) => `translate(0,${m.t + i * rowH})`);
  g.append("text").attr("x", m.l - 8).attr("y", rowH / 2 + 4).attr("text-anchor", "end").style("font", d => `${label(d) === highlight || d.team === highlight ? 700 : 500} 12px Inter`).style("fill", C.ink).text(d => d._name || label(d));
  const b = g.append("rect").attr("x", d => x(Math.min(0, value(d)))).attr("y", 3).attr("height", rowH - 6).attr("rx", 4).attr("width", 0)
    .attr("fill", d => colorFn ? colorFn(d) : (d.team === highlight ? C.red : C.grey));
  const t = g.append("text").attr("y", rowH / 2 + 4).style("font", "700 11px Inter").style("fill", C.ink).attr("x", x(0) + 4).attr("opacity", 0).text(d => fmt(value(d)));
  g.on("mouseenter", (ev, d) => TIP.show(`<b>${d._name || label(d)}</b>: ${fmt(value(d))}`, ev)).on("mousemove", ev => TIP.move(ev)).on("mouseleave", () => TIP.hide());
  onVisible(el, () => {
    b.transition().duration(900).delay((d, i) => i * 35).attr("width", d => Math.abs(x(value(d)) - x(0)));
    t.transition().duration(900).delay((d, i) => i * 35).attr("x", d => x(Math.max(0, value(d))) + 5).attr("opacity", 1);
  });
}

/* ---- scatter with average lines ---- */
function scatter(el, rows, { x: fx, y: fy, xLabel, yLabel, invertY = false, fmt = d3.format(".1f") }) {
  const W = 560, H = 420, m = { t: 20, r: 24, b: 44, l: 50 };
  const svg = svgFor(el, W, H);
  const xs = d3.scaleLinear().domain(d3.extent(rows, fx)).nice().range([m.l, W - m.r]);
  const ys = d3.scaleLinear().domain(d3.extent(rows, fy)).nice().range(invertY ? [m.t, H - m.b] : [H - m.b, m.t]);
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(xs).ticks(6));
  svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(ys).ticks(6));
  svg.append("text").attr("x", W - m.r).attr("y", H - 8).attr("text-anchor", "end").style("font", "600 11px Inter").style("fill", C.muted).text(xLabel + " →");
  svg.append("text").attr("x", 8).attr("y", m.t - 6).style("font", "600 11px Inter").style("fill", C.muted).text((invertY ? "↓ " : "↑ ") + yLabel);
  const ax = d3.mean(rows, fx), ay = d3.mean(rows, fy);
  svg.append("line").attr("x1", xs(ax)).attr("x2", xs(ax)).attr("y1", m.t).attr("y2", H - m.b).attr("stroke", C.grey).attr("stroke-dasharray", "4 4");
  svg.append("line").attr("y1", ys(ay)).attr("y2", ys(ay)).attr("x1", m.l).attr("x2", W - m.r).attr("stroke", C.grey).attr("stroke-dasharray", "4 4");
  svg.append("text").attr("x", xs(ax) + 4).attr("y", m.t + 10).style("font", "500 10px Inter").style("fill", C.muted).text("league average");
  const g = svg.selectAll("g.dot").data(rows).join("g").attr("class", "dot");
  const c = g.append("circle").attr("cx", d => xs(fx(d))).attr("cy", d => ys(fy(d))).attr("r", 0)
    .attr("fill", d => d.team === "ARS" ? C.red : C.ink).attr("opacity", d => d.team === "ARS" ? 1 : .55).attr("stroke", "#fff").attr("stroke-width", 2);
  g.append("text").attr("x", d => xs(fx(d)) + 9).attr("y", d => ys(fy(d)) + 4).style("font", d => `${d.team === "ARS" ? 800 : 500} ${d.team === "ARS" ? 13 : 10}px Inter`)
    .style("fill", d => d.team === "ARS" ? C.red : C.muted).text(d => d._name);
  g.on("mouseenter", (ev, d) => TIP.show(`<b>${d._name}</b><br>${xLabel}: ${fmt(fx(d))}<br>${yLabel}: ${fmt(fy(d))}`, ev)).on("mousemove", ev => TIP.move(ev)).on("mouseleave", () => TIP.hide());
  onVisible(el, () => c.transition().duration(700).delay((d, i) => i * 40).attr("r", d => d.team === "ARS" ? 9 : 6));
}

/* ---- cumulative lines (goals vs xG) ---- */
function cumLines(el, rows, series, { yLabel = "" } = {}) {
  const W = 560, H = 300, m = { t: 14, r: 70, b: 32, l: 40 };
  const svg = svgFor(el, W, H);
  const x = d3.scaleLinear([1, 38], [m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, d3.max(series, s => d3.max(rows, r => s.v(r)))]).nice().range([H - m.b, m.t]);
  svg.append("g").attr("class", "grid").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(10));
  svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5));
  series.forEach(s => {
    const p = svg.append("path").datum(rows).attr("fill", "none").attr("stroke", s.c).attr("stroke-width", s.w || 3)
      .attr("stroke-dasharray", s.dash || null).attr("d", d3.line().x(d => x(d.mw)).y(d => y(s.v(d))).curve(d3.curveMonotoneX));
    if (!s.dash) { const L = p.node().getTotalLength(); p.attr("stroke-dasharray", L).attr("stroke-dashoffset", L); onVisible(el, () => p.transition().duration(1600).attr("stroke-dashoffset", 0)); }
    svg.append("text").attr("x", x(38) + 6).attr("y", y(s.v(rows[37])) + 4).style("font", "700 12px Inter").style("fill", s.c).text(`${s.n} ${d3.format(".0f")(s.v(rows[37]))}`);
  });
  svg.append("rect").attr("x", m.l).attr("y", m.t).attr("width", W - m.l - m.r).attr("height", H - m.t - m.b).attr("fill", "transparent")
    .on("mousemove", ev => { const mw = Math.max(1, Math.min(38, Math.round(x.invert(d3.pointer(ev)[0])))); const r = rows[mw - 1];
      TIP.show(`<b>After MW ${mw}</b><br>` + series.map(s => `${s.n}: <b>${d3.format(".1f")(s.v(r))}</b>`).join("<br>"), ev); })
    .on("mouseleave", () => TIP.hide());
}

/* ---- donut ---- */
function donut(el, parts, { center = "", sub = "" } = {}) {
  const W = 360, H = 360, R = 160;
  const svg = svgFor(el, W, H).append("g").attr("transform", `translate(${W / 2},${H / 2})`);
  const pie = d3.pie().value(d => d.v).sort(null).padAngle(.012);
  const arc = d3.arc().innerRadius(R * .62).outerRadius(R).cornerRadius(4);
  const total = d3.sum(parts, d => d.v);
  const paths = svg.selectAll("path").data(pie(parts)).join("path").attr("fill", d => d.data.c)
    .on("mouseenter", (ev, d) => TIP.show(`<b>${d.data.k}</b><br>${d.data.v} goals (${d3.format(".0%")(d.data.v / total)})`, ev))
    .on("mousemove", ev => TIP.move(ev)).on("mouseleave", () => TIP.hide());
  svg.append("text").attr("text-anchor", "middle").attr("y", 6).style("font", "900 54px Fraunces").style("fill", C.ink).text(center);
  svg.append("text").attr("text-anchor", "middle").attr("y", 32).style("font", "600 12px Inter").style("fill", C.muted).text(sub);
  onVisible(el, () => paths.transition().duration(1200).attrTween("d", function (d) {
    const i = d3.interpolate({ startAngle: 0, endAngle: 0 }, d); return t => arc(i(t));
  }));
}

/* ---- grouped columns ---- */
function groupedColumns(el, cats, series, { fmt = d3.format("d"), yMax } = {}) {
  const W = 560, H = 320, m = { t: 20, r: 10, b: 40, l: 36 };
  const svg = svgFor(el, W, H);
  const x0 = d3.scaleBand(cats.map(c => c.k), [m.l, W - m.r]).padding(.28);
  const x1 = d3.scaleBand(series.map(s => s.n), [0, x0.bandwidth()]).padding(.08);
  const y = d3.scaleLinear().domain([0, yMax || d3.max(cats, c => d3.max(series, s => c[s.n]))]).nice().range([H - m.b, m.t]);
  svg.append("g").attr("class", "grid").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickSize(-(W - m.l - m.r)).tickFormat(""));
  svg.append("g").attr("class", "axis").attr("transform", `translate(0,${H - m.b})`).call(d3.axisBottom(x0));
  svg.append("g").attr("class", "axis").attr("transform", `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5));
  const g = svg.selectAll("g.c").data(cats).join("g").attr("transform", d => `translate(${x0(d.k)},0)`);
  const bars = g.selectAll("rect").data(d => series.map(s => ({ s, v: d[s.n], k: d.k }))).join("rect")
    .attr("x", d => x1(d.s.n)).attr("width", x1.bandwidth()).attr("y", y(0)).attr("height", 0).attr("rx", 4).attr("fill", d => d.s.c)
    .on("mouseenter", (ev, d) => TIP.show(`<b>${d.k}</b> · ${d.s.n}<br><b>${fmt(d.v)}</b>`, ev)).on("mousemove", ev => TIP.move(ev)).on("mouseleave", () => TIP.hide());
  const lbl = g.selectAll("text.v").data(d => series.map(s => ({ s, v: d[s.n] }))).join("text").attr("class", "v")
    .attr("x", d => x1(d.s.n) + x1.bandwidth() / 2).attr("y", y(0)).attr("text-anchor", "middle").style("font", "700 12px Inter").style("fill", C.ink).attr("opacity", 0).text(d => fmt(d.v));
  onVisible(el, () => {
    bars.transition().duration(900).delay((d, i) => i * 60).attr("y", d => y(d.v)).attr("height", d => y(0) - y(d.v));
    lbl.transition().duration(900).delay((d, i) => i * 60).attr("y", d => y(d.v) - 6).attr("opacity", 1);
  });
  legend(el, series.map(s => [s.c, s.n]));
}

/* ---- 38-game results strip ---- */
function resultStrip(el, data, colorBy = "res") {
  const res = data.race.arsenal_results;
  el.innerHTML = "";
  const wrap = d3.select(el).append("div").style("display", "grid").style("grid-template-columns", "repeat(19, 1fr)").style("gap", "6px");
  wrap.selectAll("div").data(res).join("div")
    .style("aspect-ratio", "1").style("border-radius", "8px").style("display", "grid").style("place-items", "center")
    .style("font", "700 11px Inter").style("color", "#fff").style("cursor", "default")
    .style("background", d => colorBy === "venue" ? (d.venue === "Home" ? C.red : C.ink) : d.res === "W" ? C.red : d.res === "D" ? C.gold : C.ink)
    .style("opacity", 0).style("transform", "scale(.6)")
    .text(d => d.res)
    .on("mouseenter", (ev, d) => TIP.show(`<b>MW ${d.mw}</b> · ${d.date}<br>${d.venue === "Home" ? "vs" : "at"} ${NAME(data, d.opp)} <b>${d.gf}-${d.ga}</b><br>xG ${d.xg.toFixed(2)} – xGA ${d.xga.toFixed(2)}`, ev))
    .on("mousemove", ev => TIP.move(ev)).on("mouseleave", () => TIP.hide())
    .transition().delay((d, i) => i * 25).duration(400).style("opacity", 1).style("transform", "scale(1)");
}

/* Shared behaviour: top bar, scroll progress, reveal-on-scroll, number counters, tooltips, table of contents. */
(function () {
  const PAGES = [
    ["index.html", "Start"],
    ["learn.html", "Learn the basics"],
    ["build.html", "How we built it"],
    ["findings.html", "The 8 answers"],
    ["report.html", "Report tour"],
    ["defend.html", "Defend it"],
  ];
  const here = location.pathname.split("/").pop() || "index.html";

  // top bar
  const bar = document.createElement("header");
  bar.className = "topbar";
  bar.innerHTML = `<div class="wrap">
      <a class="brand" href="index.html" aria-label="Home">
        <svg class="crest" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="18" fill="#DB0007"/>
        <path d="M20 7 L30 13 V24 C30 29 25 33 20 34 C15 33 10 29 10 24 V13 Z" fill="none" stroke="#fff" stroke-width="2"/>
        <text x="20" y="25" text-anchor="middle" font-family="Fraunces, serif" font-weight="900" font-size="12" fill="#fff">85</text></svg>
        The Title Season</a>
      <button class="menu-btn" aria-label="Menu">Menu</button>
      <nav class="nav">${PAGES.map(([h, t]) => `<a href="${h}" class="${h === here ? "on" : ""}">${t}</a>`).join("")}</nav>
    </div><div class="progress"></div>`;
  document.body.prepend(bar);
  bar.querySelector(".menu-btn").addEventListener("click", () => bar.querySelector(".nav").classList.toggle("open"));
  const prog = bar.querySelector(".progress");
  addEventListener("scroll", () => {
    const h = document.documentElement;
    prog.style.width = (100 * h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)) + "%";
  }, { passive: true });

  // footer
  const f = document.createElement("footer");
  const i = PAGES.findIndex(p => p[0] === here);
  const next = PAGES[i + 1];
  f.innerHTML = `<div class="wrap" style="display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between;align-items:center">
     <div><b style="color:#fff;font-family:Fraunces,serif;font-size:20px">The Title Season</b><br>
     Study guide for our Data Visualization project: <i>Why did Arsenal win the 2025/26 Premier League?</i><br>
     Faculty of Computer and Data Sciences, Alexandria University.</div>
     ${next ? `<a class="btn" style="background:#DB0007" href="${next[0]}">Next: ${next[1]} →</a>` : `<a class="btn" style="background:#DB0007" href="index.html">Back to the start ↑</a>`}
   </div>`;
  document.body.append(f);

  // reveal on scroll
  const io = new IntersectionObserver((es) => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }), { threshold: 0.12 });
  document.querySelectorAll(".reveal").forEach(el => io.observe(el));

  // counters: <span data-count="85" data-dec="0">
  const co = new IntersectionObserver((es) => es.forEach(e => {
    if (!e.isIntersecting) return;
    co.unobserve(e.target);
    const el = e.target, end = parseFloat(el.dataset.count), dec = +(el.dataset.dec || 0), pre = el.dataset.pre || "", suf = el.dataset.suf || "";
    const t0 = performance.now(), dur = +(el.dataset.dur || 1400);
    const step = (t) => {
      const p = Math.min(1, (t - t0) / dur), k = 1 - Math.pow(1 - p, 3);
      el.textContent = pre + (end * k).toFixed(dec) + suf;
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }), { threshold: 0.4 });
  document.querySelectorAll("[data-count]").forEach(el => co.observe(el));

  // side table of contents highlight
  const toc = document.querySelector(".toc");
  if (toc) {
    const links = [...toc.querySelectorAll("a[href^='#']")];
    const map = new Map(links.map(a => [a.getAttribute("href").slice(1), a]));
    const so = new IntersectionObserver((es) => es.forEach(e => {
      if (e.isIntersecting) { links.forEach(a => a.classList.remove("on")); map.get(e.target.id)?.classList.add("on"); }
    }), { rootMargin: "-30% 0px -65% 0px" });
    map.forEach((_, id) => { const s = document.getElementById(id); if (s) so.observe(s); });
  }

  // flashcards
  document.querySelectorAll(".flash").forEach(c => c.addEventListener("click", () => c.classList.toggle("flip")));

  // global tooltip
  const tip = document.createElement("div");
  tip.className = "tip";
  document.body.append(tip);
  window.TIP = {
    show(html, ev) { tip.innerHTML = html; tip.classList.add("on"); this.move(ev); },
    move(ev) {
      const x = Math.min(innerWidth - 280, ev.clientX + 14), y = ev.clientY + 16;
      tip.style.left = x + "px"; tip.style.top = (y + tip.offsetHeight > innerHeight ? ev.clientY - tip.offsetHeight - 10 : y) + "px";
    },
    hide() { tip.classList.remove("on"); },
  };

  // data loader shared by pages
  window.loadData = () => fetch("assets/data.json").then(r => r.json());
})();

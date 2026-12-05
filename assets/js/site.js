/* PsychLogic site script: menu, search, reveal, lectures, video player, reading progress. No libraries. */
{
  const d = document, $ = (s, r = d) => r.querySelector(s), $$ = (s, r = d) => [...r.querySelectorAll(s)];
  d.documentElement.classList.add("js");
  const root = d.body.dataset.root || "";
  const preview = d.body.dataset.preview === "1";
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const url = (u) => root + u + (preview && u.endsWith("/") ? "index.html" : "");

  // mobile menu
  const menu = $(".menu-btn");
  if (menu) menu.addEventListener("click", () => {
    const open = d.body.classList.toggle("menu-open");
    menu.setAttribute("aria-expanded", String(open));
  });
  const closeMenu = () => {
    d.body.classList.remove("menu-open");
    menu?.setAttribute("aria-expanded", "false");
  };
  $$(".links a").forEach((a) => a.addEventListener("click", closeMenu));
  d.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && d.body.classList.contains("menu-open")) {
      closeMenu();
      menu.focus();
    }
  });

  const registration = $("#registration-dialog");
  if (registration) {
    let registrationTrigger;
    $$("[data-registration]").forEach((button) => button.addEventListener("click", () => {
      registrationTrigger = button;
      $("#registration-message", registration).textContent =
        "Enrollment for " + button.dataset.registration + " is currently closed.";
      registration.showModal();
    }));
    registration.addEventListener("close", () => {
      if (registration.returnValue === "lectures") {
        $("#vrail").focus();
      } else {
        registrationTrigger?.focus();
      }
      registration.returnValue = "";
    });
    $("[data-close-registration]", registration).addEventListener("click", () => registration.close("lectures"));
  }
  $$(".registration-dialog, .vmodal").forEach((dialog) => {
    dialog.addEventListener("click", (event) => {
      if (event.target !== dialog) return;
      const bounds = dialog.getBoundingClientRect();
      if (event.clientX < bounds.left || event.clientX > bounds.right ||
          event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
    });
  });

  // search over blog/search-index.json
  let index = null;
  const loadIndex = () => index || (index = fetch(root + "blog/search-index.json").then((r) => r.json()).catch(() => []));
  const score = (item, words) => {
    const hay = (item.t + " " + item.k + " " + item.c + " " + item.d).toLowerCase();
    let s = 0;
    for (const w of words) {
      if (!hay.includes(w)) return 0;
      s += item.t.toLowerCase().includes(w) ? 3 : 1;
    }
    return s;
  };
  $$("[data-search]").forEach((input) => {
    const box = input.closest(".search"), list = $(".search-results", box);
    const run = async () => {
      const q = input.value.trim().toLowerCase();
      if (q.length < 2) { list.hidden = true; return; }
      const words = q.split(/\s+/);
      const hits = (await loadIndex()).map((it) => [score(it, words), it]).filter((x) => x[0]).sort((a, b) => b[0] - a[0]).slice(0, 7);
      list.innerHTML = hits.length
        ? hits.map(([, it]) => `<li><a href="${esc(url(it.u))}"><b>${esc(it.t)}</b><small>${esc(it.c)}</small></a></li>`).join("")
        : `<li><a href="mailto:team@psychlogic.in?subject=${encodeURIComponent("Topic request: " + input.value)}"><b>No guide yet for “${esc(input.value)}”</b><small>Ask us to write it</small></a></li>`;
      list.hidden = false;
    };
    input.addEventListener("focus", loadIndex, { once: true });
    input.addEventListener("input", run);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { list.hidden = true; }
      if (e.key === "Enter") { const first = $("a", list); if (first) { e.preventDefault(); location.href = first.href; } }
    });
    d.addEventListener("click", (e) => { if (!box.contains(e.target)) list.hidden = true; });
    const pre = new URLSearchParams(location.search).get("q");
    if (pre) { input.value = pre; run(); }
  });

  // scroll-in animations
  const anims = $$("[data-anim], .reveal");
  if ("IntersectionObserver" in window && !reduce) {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { rootMargin: "0px 0px -10% 0px" });
    anims.forEach((el, i) => { if (el.classList.contains("reveal") && !el.style.getPropertyValue("--d")) el.style.setProperty("--d", (i % 3) * 0.1 + "s"); io.observe(el); });
  } else anims.forEach((el) => el.classList.add("in"));

  // statement: words light up as it scrolls through the screen
  const scrub = $(".scrub");
  let scrubWords = [];
  if (scrub) {
    scrub.innerHTML = scrub.textContent.trim().split(/\s+/).map((w) => `<span class="sw">${esc(w)}</span>`).join(" ");
    scrubWords = $$(".sw", scrub);
  }

  // sticky story: the step in the middle of the screen picks the picture
  const steps = $$(".story-step"), frames = $$(".story-frame");
  if (steps.length && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      const n = e.target.dataset.step;
      steps.forEach((s) => s.classList.toggle("on", s === e.target));
      frames.forEach((f) => f.classList.toggle("on", f.dataset.frame === n));
    }), { rootMargin: "-45% 0px -45% 0px" });
    steps.forEach((s) => io.observe(s));
  }

  // parallax + scrub, one frame-throttled scroll handler
  const par = reduce ? [] : $$("[data-speed]");
  let ticking = false;
  const onScroll = () => {
    ticking = false;
    const vh = innerHeight;
    par.forEach((el) => {
      const r = el.parentElement.getBoundingClientRect();
      const mid = r.top + r.height / 2 - vh / 2;
      el.style.transform = `translate3d(0, ${(-mid * parseFloat(el.dataset.speed)).toFixed(1)}px, 0)`;
    });
    if (scrubWords.length) {
      const r = scrub.getBoundingClientRect();
      const p = reduce ? 1 : Math.min(1, Math.max(0, (vh * 0.85 - r.top) / (r.height + vh * 0.35)));
      const lit = Math.round(p * scrubWords.length);
      scrubWords.forEach((w, i) => w.classList.toggle("lit", i < lit));
    }
  };
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  addEventListener("resize", onScroll);
  onScroll();

  // lecture thumbnails and the player
  const thumb = (id, title, dur) => {
    const bystander = id === "k2KnI86anMA";
    const label = bystander ? "The Bystander Effect" : title;
    return `<span class="lec-thumb${bystander ? " lec-thumb-bystander" : ""}">
      <span class="lec-fallback" aria-hidden="true">${esc(label)}</span>
      <img class="youtube-thumb" src="https://i.ytimg.com/vi/${encodeURIComponent(id)}/mqdefault.jpg"
        loading="lazy" decoding="async" alt="" width="320" height="180">
      <span class="lec-play" aria-hidden="true">▶</span>
      ${dur ? `<span class="lec-dur">${esc(dur)}</span>` : ""}
    </span>`;
  };
  const checkThumbnails = (container) => {
    $$(".youtube-thumb", container).forEach((img) => {
      const update = () => img.classList.toggle("loaded", img.naturalWidth >= 300);
      img.addEventListener("load", update);
      img.addEventListener("error", update);
      if (img.complete) update();
    });
  };
  const modal = $("#vmodal");
  let videoTrigger;
  const youtube = (id) => "https://www.youtube.com/watch?v=" + encodeURIComponent(id);
  const openVideo = (id, title, trigger) => {
    if (!modal) { location.href = youtube(id); return; }
    videoTrigger = trigger;
    $(".vframe", modal).innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0" title="${esc(title)}" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
    $("#video-title", modal).textContent = title;
    $(".video-youtube", modal).href = youtube(id);
    modal.showModal();
  };
  modal?.addEventListener("close", () => {
    $(".vframe", modal).replaceChildren();
    videoTrigger?.focus();
  });
  const tabs = $("#vtabs"), rail = $("#vrail"), playlist = $("#playlist-meta");
  if (tabs && rail && window.PL_VIDEOS) {
    const topics = window.PL_VIDEOS;
    const videos = new Map(topics.flatMap((list) => list.items).map((item) => [item[0], item]));
    const featured = (window.PL_FEATURED || []).map((id) => videos.get(id)).filter(Boolean);
    const lists = featured.length ? [{ key: "featured", label: "Start here", items: featured }, ...topics] : topics;
    tabs.innerHTML = lists.map((list, i) => `<button type="button" role="tab" id="playlist-${i}" aria-controls="vrail" aria-selected="false" data-i="${i}">${esc(list.label)}</button>`).join("");
    const buttons = $$("button", tabs);
    const show = (i) => {
      const list = lists[i];
      rail.innerHTML = list.items.map(([id, title, dur], k) => `<button type="button" class="lec" style="--k:${k}" data-id="${esc(id)}" data-title="${esc(title)}">${thumb(id, title, dur)}<b>${esc(title)}</b></button>`).join("");
      rail.classList.toggle("rail-featured", list.key === "featured");
      checkThumbnails(rail);
      rail.scrollTo({ left: 0 });
      rail.setAttribute("aria-labelledby", buttons[i].id);
      buttons.forEach((button, n) => {
        button.setAttribute("aria-selected", String(n === i));
        button.tabIndex = n === i ? 0 : -1;
      });
      playlist.hidden = !list.playlist;
      if (list.playlist) {
        $("p", playlist).textContent = list.blurb;
        $("a", playlist).href = "https://www.youtube.com/playlist?list=" + encodeURIComponent(list.playlist);
      }
    };
    tabs.addEventListener("click", (event) => {
      const button = event.target.closest("button");
      if (button) show(Number(button.dataset.i));
    });
    tabs.addEventListener("keydown", (event) => {
      const from = buttons.indexOf(event.target);
      if (from < 0) return;
      const next = {
        ArrowLeft: (from + buttons.length - 1) % buttons.length,
        ArrowRight: (from + 1) % buttons.length,
        Home: 0,
        End: buttons.length - 1
      }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      show(next);
      buttons[next].focus();
    });
    rail.addEventListener("click", (event) => {
      const card = event.target.closest(".lec");
      if (card) openVideo(card.dataset.id, card.dataset.title, card);
    });
    const requested = lists.findIndex((list) => list.key === new URLSearchParams(location.search).get("series"));
    show(Math.max(0, requested));
  }
  $$(".vembed[data-yt]").forEach((box) => {
    const id = box.dataset.yt, title = box.dataset.title || "PsychLogic lecture";
    box.innerHTML = `<button type="button" aria-label="Play ${esc(title)}">${thumb(id, title, box.dataset.dur)}<span class="cap">Watch: ${esc(title)}</span></button>`;
    checkThumbnails(box);
    $("button", box).addEventListener("click", () => {
      box.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0" title="${esc(title)}" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
    });
  });

  // reading progress + table of contents highlight
  const bar = $(".progress");
  if (bar) {
    const upd = () => { const h = d.documentElement.scrollHeight - innerHeight; bar.style.transform = `scaleX(${h > 0 ? scrollY / h : 0})`; };
    addEventListener("scroll", upd, { passive: true }); upd();
  }
  const tl = $$(".toc a[href^='#']");
  if (tl.length && "IntersectionObserver" in window) {
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      tl.forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + e.target.id));
    }), { rootMargin: "-20% 0px -70% 0px" });
    tl.forEach((a) => { const h = d.getElementById(a.getAttribute("href").slice(1)); if (h) io.observe(h); });
  }
}

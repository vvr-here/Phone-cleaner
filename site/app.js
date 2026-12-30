/* Phone Cleaner India — Interactive vanilla JS (responsive, white default, zero deps) */
(function () {
  "use strict";

  var THEME_KEY = "pci-theme";
  var DEFAULT_REPO = "https://github.com/vvr-here/Phone-cleaner";
  var root = document.documentElement;
  var prefersReduced =
    window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var SUN_ICON =
    '<svg class="theme-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<circle cx="12" cy="12" r="4"></circle>' +
    '<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"></path>' +
    "</svg>";

  var MOON_ICON =
    '<svg class="theme-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path>' +
    "</svg>";

  var MENU_ICON =
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">' +
    '<path d="M4 7h16M4 12h16M4 17h16"></path></svg>';

  var CLOSE_ICON =
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">' +
    '<path d="M6 6l12 12M18 6L6 18"></path></svg>';

  // Toast Notification
  var toastEl = document.createElement("div");
  toastEl.className = "toast";
  toastEl.setAttribute("role", "status");
  toastEl.setAttribute("aria-live", "polite");
  document.body.appendChild(toastEl);
  var toastTimer = null;

  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add("visible");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      toastEl.classList.remove("visible");
    }, 1850);
  }

  // Theme Toggle (Light / White default always)
  var themeBtn = document.getElementById("theme-toggle");
  var themeMeta = document.querySelector('meta[name="theme-color"]');

  function applyTheme(mode) {
    var active = mode === "dark" ? "dark" : "light";
    var isDark = active === "dark";
    root.setAttribute("data-theme", active);
    if (themeMeta) {
      themeMeta.setAttribute("content", isDark ? "#0b110e" : "#ffffff");
    }
    if (themeBtn) {
      themeBtn.innerHTML =
        (isDark ? SUN_ICON : MOON_ICON) +
        '<span class="theme-label">' +
        (isDark ? "Light" : "Dark") +
        "</span>";
      themeBtn.setAttribute(
        "aria-label",
        isDark ? "Switch to light theme" : "Switch to dark theme"
      );
      themeBtn.setAttribute(
        "title",
        isDark ? "Switch to light theme" : "Switch to dark theme"
      );
    }
  }

  var savedTheme = null;
  try {
    savedTheme = localStorage.getItem(THEME_KEY);
  } catch (_) {}
  applyTheme(savedTheme === "dark" ? "dark" : "light");

  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(THEME_KEY, next);
      } catch (_) {}
      applyTheme(next);
      showToast(next === "dark" ? "Dark theme enabled" : "Light theme enabled");
    });
  }

  // Mobile Navigation Drawer
  var menuBtn = document.getElementById("menu-toggle");
  var navLinks = document.getElementById("nav-links");

  function setMenuOpen(open) {
    if (!menuBtn || !navLinks) return;
    navLinks.classList.toggle("open", open);
    menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    menuBtn.setAttribute("aria-label", open ? "Close navigation menu" : "Open navigation menu");
    menuBtn.innerHTML = open ? CLOSE_ICON : MENU_ICON;
  }

  if (menuBtn && navLinks) {
    setMenuOpen(false);
    menuBtn.addEventListener("click", function (ev) {
      ev.stopPropagation();
      setMenuOpen(!navLinks.classList.contains("open"));
    });
    navLinks.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        setMenuOpen(false);
      });
    });
    document.addEventListener("click", function (ev) {
      if (
        navLinks.classList.contains("open") &&
        !navLinks.contains(ev.target) &&
        !menuBtn.contains(ev.target)
      ) {
        setMenuOpen(false);
      }
    });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 780) setMenuOpen(false);
    });
  }

  // Scroll Progress Bar, Header Elevation & Back to Top
  var progressBar = document.createElement("div");
  progressBar.className = "scroll-progress";
  progressBar.setAttribute("aria-hidden", "true");
  document.body.appendChild(progressBar);

  var header = document.querySelector(".site-header");

  var backTop = document.createElement("button");
  backTop.type = "button";
  backTop.className = "back-top";
  backTop.setAttribute("aria-label", "Back to top");
  backTop.setAttribute("title", "Back to top");
  backTop.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M18 15l-6-6-6 6"></path></svg>';
  document.body.appendChild(backTop);

  backTop.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  function onScroll() {
    var scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
    var docHeight =
      document.documentElement.scrollHeight - document.documentElement.clientHeight;
    var pct = docHeight > 0 ? Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)) : 0;
    progressBar.style.width = pct.toFixed(2) + "%";
    if (header) header.classList.toggle("scrolled", scrollTop > 10);
    backTop.classList.toggle("visible", scrollTop > 280);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Gentle Mouse-Tracking Spotlight Sheen
  document
    .querySelectorAll(".card, .mini-card, .stat-card, .preview-card")
    .forEach(function (el) {
      el.addEventListener("pointermove", function (ev) {
        if (ev.pointerType !== "mouse") return;
        var rect = el.getBoundingClientRect();
        el.style.setProperty("--mx", (ev.clientX - rect.left).toFixed(1) + "px");
        el.style.setProperty("--my", (ev.clientY - rect.top).toFixed(1) + "px");
      });
    });

  // Scroll Reveal with Stagger
  document.querySelectorAll("[data-stagger]").forEach(function (group) {
    Array.prototype.slice.call(group.children).forEach(function (child, idx) {
      if (!child.style.getPropertyValue("--reveal-delay")) {
        child.style.setProperty("--reveal-delay", Math.min(idx * 60, 300) + "ms");
      }
    });
  });

  var revealItems = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && revealItems.length && !prefersReduced) {
    var revealObs = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            revealObs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.07, rootMargin: "0px 0px -20px 0px" }
    );
    revealItems.forEach(function (el) {
      if (!el.classList.contains("in-view")) revealObs.observe(el);
    });
  } else {
    revealItems.forEach(function (el) {
      el.classList.add("in-view");
    });
  }

  // Animated Stat Count-Up
  var countEls = document.querySelectorAll("[data-count]");
  function runCountUp(el) {
    var target = parseInt(el.getAttribute("data-count") || "0", 10);
    var suffix = el.getAttribute("data-suffix") || "";
    if (prefersReduced || target === 0) {
      el.textContent = target + suffix;
      return;
    }
    var duration = 680;
    var start = performance.now();
    function tick(now) {
      var t = Math.min(1, (now - start) / duration);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = Math.round(eased * target) + suffix;
      if (t < 1) {
        requestAnimationFrame(tick);
      } else {
        el.textContent = target + suffix;
      }
    }
    requestAnimationFrame(tick);
  }

  if (countEls.length) {
    if ("IntersectionObserver" in window && !prefersReduced) {
      var countObs = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              runCountUp(entry.target);
              countObs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.4 }
      );
      countEls.forEach(function (el) {
        countObs.observe(el);
      });
    } else {
      countEls.forEach(runCountUp);
    }
  }

  // Copy Helper
  function copyText(text, btn, label) {
    var original = btn.dataset.origLabel || btn.textContent;
    btn.dataset.origLabel = original;

    function done() {
      btn.textContent = "✓ Copied";
      btn.classList.add("copied");
      showToast((label || "Text") + " copied to clipboard");
      setTimeout(function () {
        btn.textContent = original;
        btn.classList.remove("copied");
      }, 1500);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(fallback);
    } else {
      fallback();
    }

    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
      } catch (_) {}
      document.body.removeChild(ta);
      done();
    }
  }

  document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var target = document.getElementById(btn.getAttribute("data-copy-target"));
      var label = btn.getAttribute("data-copy-label") || "Prompt";
      if (target) copyText(target.textContent, btn, label);
    });
  });

  // Hero Interactive Mock Checklist (Home page)
  var mockBoxes = document.querySelectorAll(".mock-item input[type='checkbox']");
  var mockCountEl = document.getElementById("mock-count");
  var mockBarEl = document.getElementById("mock-bar-fill");

  function updateMockChecklist() {
    if (!mockBoxes.length) return;
    var checked = 0;
    mockBoxes.forEach(function (box) {
      var row = box.closest(".mock-item");
      if (row) row.classList.toggle("is-checked", box.checked);
      if (box.checked) checked += 1;
    });
    if (mockCountEl) {
      mockCountEl.textContent =
        checked + " of " + mockBoxes.length + " sample apps selected";
    }
    if (mockBarEl) {
      var pct = Math.round((checked / mockBoxes.length) * 100);
      mockBarEl.style.width = pct + "%";
    }
  }

  if (mockBoxes.length) {
    mockBoxes.forEach(function (box) {
      box.addEventListener("change", updateMockChecklist);
    });
    updateMockChecklist();
  }

  // Segmented Tab Switcher (Prompts Hub)
  var tabBar = document.querySelector(".tab-bar");
  var tabBtns = Array.prototype.slice.call(document.querySelectorAll(".tab-btn[role='tab']"));
  var tabPanels = Array.prototype.slice.call(document.querySelectorAll(".tab-panel[role='tabpanel']"));

  function activateTab(index, shouldFocus) {
    if (!tabBar || !tabBtns.length) return;
    var idx = Math.max(0, Math.min(tabBtns.length - 1, index));
    tabBar.setAttribute("data-active", String(idx));
    tabBtns.forEach(function (btn, i) {
      var active = i === idx;
      btn.setAttribute("aria-selected", active ? "true" : "false");
      btn.setAttribute("tabindex", active ? "0" : "-1");
      if (active && shouldFocus) btn.focus();
    });
    tabPanels.forEach(function (panel, i) {
      panel.hidden = i !== idx;
    });
  }

  if (tabBtns.length) {
    tabBtns.forEach(function (btn, idx) {
      btn.addEventListener("click", function () {
        activateTab(idx, false);
      });
      btn.addEventListener("keydown", function (ev) {
        if (ev.key === "ArrowRight") {
          ev.preventDefault();
          activateTab((idx + 1) % tabBtns.length, true);
        } else if (ev.key === "ArrowLeft") {
          ev.preventDefault();
          activateTab((idx - 1 + tabBtns.length) % tabBtns.length, true);
        }
      });
    });

    document.querySelectorAll("[data-open-tab]").forEach(function (link) {
      link.addEventListener("click", function () {
        var idx = parseInt(link.getAttribute("data-open-tab") || "0", 10);
        activateTab(idx, false);
      });
    });
  }

  // Repo URL Live One-Liner + Reset
  var repoInput = document.getElementById("repo-url");
  var oneLinerEl = document.getElementById("one-liner-text");
  var resetRepoBtn = document.getElementById("reset-repo-url");

  function updateOneLiner() {
    if (!repoInput || !oneLinerEl) return;
    var url = repoInput.value.trim() || DEFAULT_REPO;
    oneLinerEl.textContent =
      "Install " +
      url +
      " locally on my laptop, read AGENTS.md and PROMPT.md, and safely clean my connected phone.";
    if (resetRepoBtn) {
      resetRepoBtn.style.display = url === DEFAULT_REPO ? "none" : "inline-flex";
    }
  }
  if (repoInput && oneLinerEl) {
    repoInput.addEventListener("input", updateOneLiner);
    if (resetRepoBtn) {
      resetRepoBtn.addEventListener("click", function () {
        repoInput.value = DEFAULT_REPO;
        updateOneLiner();
        showToast("Reset to default repository URL");
      });
    }
    updateOneLiner();
  }

  // Universal Prompt Focus Chips + Expand + Word Count
  var fullPromptEl = document.getElementById("full-prompt-text");
  var basePrompt = fullPromptEl ? fullPromptEl.textContent : "";
  var focusStatus = document.getElementById("focus-status");
  var focusStatusText = document.getElementById("focus-status-text");
  var clearFocusBtn = document.getElementById("clear-focus");
  var promptMeta = document.getElementById("prompt-meta");
  var expandPromptBtn = document.getElementById("expand-prompt");

  function updatePromptMeta() {
    if (!fullPromptEl || !promptMeta) return;
    var txt = fullPromptEl.textContent;
    var words = txt.trim() ? txt.trim().split(/\s+/).length : 0;
    promptMeta.textContent = words + " words · 1 universal prompt · copy & paste anywhere";
  }

  function setFocus(focus, label) {
    if (fullPromptEl) {
      fullPromptEl.textContent = focus ? basePrompt + "\n\nFocus: " + focus : basePrompt;
    }
    if (focusStatus && focusStatusText) {
      if (focus) {
        focusStatusText.textContent = "Focus appended: " + (label || focus);
        focusStatus.classList.add("visible");
      } else {
        focusStatus.classList.remove("visible");
      }
    }
    updatePromptMeta();
  }

  var focusChips = document.querySelectorAll(".chip[data-focus]");
  focusChips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      var focus = chip.getAttribute("data-focus") || "";
      var wasActive = chip.getAttribute("aria-pressed") === "true";
      focusChips.forEach(function (c) {
        c.setAttribute("aria-pressed", "false");
      });
      if (wasActive) {
        setFocus("", "");
        showToast("Focus filter cleared");
      } else {
        chip.setAttribute("aria-pressed", "true");
        setFocus(focus, chip.textContent.trim());
        showToast("Focus added: " + chip.textContent.trim());
      }
    });
  });

  if (clearFocusBtn) {
    clearFocusBtn.addEventListener("click", function () {
      focusChips.forEach(function (c) {
        c.setAttribute("aria-pressed", "false");
      });
      setFocus("", "");
      showToast("Focus filter cleared");
    });
  }

  if (expandPromptBtn && fullPromptEl) {
    expandPromptBtn.addEventListener("click", function () {
      var expanded = fullPromptEl.classList.toggle("expanded");
      expandPromptBtn.textContent = expanded ? "Collapse view" : "Expand full prompt";
    });
  }

  updatePromptMeta();

  // Brand Compatibility Quick-Checker (accurate to profiles/*.json)
  var BRAND_DATA = [
    {
      key: "xiaomi",
      title: "Xiaomi / Redmi / POCO (India)",
      skins: "MIUI · HyperOS",
      profile: "profiles/xiaomi-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["xiaomi", "redmi", "poco", "mi", "miui", "hyperos"],
      safe: [
        "MSA system ads (com.miui.msa.global)",
        "MIUI Analytics & daemons",
        "GetApps, Glance & Mi Browser"
      ],
      protected: [
        "MIUI Security Center (com.miui.securitycenter)",
        "Xiaomi Find Device (com.xiaomi.finddevice)",
        "UPI apps, banks, WhatsApp & active launcher"
      ]
    },
    {
      key: "samsung",
      title: "Samsung Galaxy (India)",
      skins: "One UI",
      profile: "profiles/samsung-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["samsung", "galaxy", "one ui", "oneui"],
      safe: [
        "AppCloud / ironSource installers",
        "Samsung Free, Tips & Sticker Center",
        "AR Emoji, AR Zone & Gaming Hub"
      ],
      protected: [
        "One UI core, telephony & Play Services",
        "Samsung/Google keyboards & active launcher",
        "UPI apps, DigiLocker, banks & WhatsApp"
      ]
    },
    {
      key: "bbk_oplus",
      title: "Realme / OPPO / OnePlus (India)",
      skins: "Realme UI · ColorOS · OxygenOS",
      profile: "profiles/realme-oppo-oneplus-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["realme", "oppo", "oneplus", "coloros", "oxygenos", "realme ui"],
      safe: [
        "App Market (HeyTap) & Game Center",
        "Lock Screen Magazine / Glance",
        "HeyTap Browser, Music & ColorOS Video"
      ],
      protected: [
        "Security Center (com.coloros/oplus.safecenter)",
        "Calls, SMS, Play Store & active launcher",
        "UPI apps, banks, WhatsApp & user media"
      ]
    },
    {
      key: "vivo",
      title: "Vivo / iQOO (India)",
      skins: "FuntouchOS · OriginOS",
      profile: "profiles/vivo-iqoo-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["vivo", "iqoo", "funtouch", "originos"],
      safe: [
        "V-Appstore, Vivo Browser & Game Center",
        "Lock Screen Poster & Vivo.com promos",
        "Vivo Tips & Feedback telemetry"
      ],
      protected: [
        "Vivo Security Center (com.vivo.safecenter)",
        "Telephony, SIM, Play Services & launcher",
        "UPI apps, banks, DigiLocker & WhatsApp"
      ]
    },
    {
      key: "transsion",
      title: "Tecno / Infinix / itel (India)",
      skins: "HiOS · XOS · itel OS",
      profile: "profiles/transsion-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["tecno", "infinix", "itel", "transsion", "hios", "xos"],
      safe: [
        "Palm Store, AHA Games & Phoenix Browser",
        "Visha Player & Boomplay promos",
        "HiOS / XOS Lock Screen Magazine"
      ],
      protected: [
        "Phone Master (com.transsion.phonemaster)",
        "Core Android OS, SIM, Play Services & launcher",
        "UPI apps, banks, WhatsApp & user files"
      ]
    },
    {
      key: "motorola",
      title: "Motorola (India)",
      skins: "MyUX · Hello UI",
      profile: "profiles/motorola-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["motorola", "moto", "myux", "hello ui"],
      safe: [
        "Moto App Recommendations & Retail Demo",
        "Taboola Live Lock Screen & Glance",
        "Moto Care telemetry & promo alerts"
      ],
      protected: [
        "Core Moto gestures (chop light / twist camera)",
        "Telephony, Play Store & active launcher",
        "UPI apps, banks, DigiLocker & WhatsApp"
      ]
    },
    {
      key: "clean",
      title: "Nothing / CMF / Pixel / Lava / HMD",
      skins: "Nothing OS · Pixel UI · Stock Android",
      profile: "profiles/nothing-pixel-lava-india.json",
      badge: "Supported",
      badgeClass: "tag-safe",
      aliases: ["nothing", "cmf", "pixel", "google", "lava", "micromax", "nokia", "hmd", "karbonn"],
      safe: [
        "Pixel Tips & HMD activation stubs",
        "AppCloud installer (Nokia/HMD budget models)",
        "Common Meta/partner stubs & storage clutter"
      ],
      protected: [
        "Stock OS, Play Services, WebView & keyboard",
        "Camera, telephony & last HOME launcher",
        "UPI apps, banks, WhatsApp & backups"
      ]
    },
    {
      key: "ios",
      title: "Apple iPhone (iOS)",
      skins: "iOS",
      profile: "Honest limitation",
      badge: "Manual tips only",
      badgeClass: "tag-earth",
      aliases: ["iphone", "apple", "ios", "ipad"],
      safe: [
        "iOS blocks USB/third-party system debloating",
        "Prompt gives brief manual Storage & Safari tips",
        "Zero risky commands or fake promises"
      ],
      protected: [
        "All system apps and third-party caches stay intact",
        "No USB Debugging or ADB connection required",
        "This website itself works smoothly on iPhone Safari"
      ]
    }
  ];

  var brandSearch = document.getElementById("brand-search");
  var brandResult = document.getElementById("brand-result");
  var brandPills = document.querySelectorAll(".brand-pill[data-brand]");

  function renderBrand(entry) {
    if (!brandResult || !entry) return;
    brandPills.forEach(function (pill) {
      pill.classList.toggle("active", pill.getAttribute("data-brand") === entry.key);
    });
    var safeHtml = entry.safe.map(function (s) { return "<li>" + s + "</li>"; }).join("");
    var protHtml = entry.protected.map(function (s) { return "<li>" + s + "</li>"; }).join("");
    brandResult.innerHTML =
      '<div class="checker-head">' +
        '<div><strong>' + entry.title + '</strong> <span class="card-meta">· ' + entry.skins + '</span></div>' +
        '<span class="tag ' + entry.badgeClass + '">' + entry.badge + '</span>' +
      '</div>' +
      '<div class="card-meta">Profile source: <code>' + entry.profile + '</code></div>' +
      '<div class="checker-cols">' +
        '<div><span class="tag tag-safe">' + (entry.key === "ios" ? "What to expect" : "Typical removable items") + '</span>' +
        '<ul class="checker-list">' + safeHtml + '</ul></div>' +
        '<div><span class="tag tag-stop">Always kept untouched</span>' +
        '<ul class="checker-list">' + protHtml + '</ul></div>' +
      '</div>';
  }

  function lookupBrand(query) {
    var q = (query || "").trim().toLowerCase();
    if (!q) {
      renderBrand(BRAND_DATA[0]);
      return;
    }
    var found = BRAND_DATA.find(function (b) {
      return (
        b.key === q ||
        b.title.toLowerCase().indexOf(q) !== -1 ||
        b.aliases.some(function (a) { return a.indexOf(q) !== -1 || q.indexOf(a) !== -1; })
      );
    });
    if (found) {
      renderBrand(found);
    } else if (brandResult) {
      brandPills.forEach(function (pill) { pill.classList.remove("active"); });
      brandResult.innerHTML =
        '<div class="checker-head"><strong>No exact preset for "' +
        q.replace(/[<>&"]/g, "") +
        '"</strong><span class="tag tag-rec">Universal fallback</span></div>' +
        '<p style="margin:0;font-size:0.88rem;">Any Android phone still gets scanned with <code>common-india-bloat.json</code>, storage clutter rules, Private DNS checks, and the full 69+ package safety denylist.</p>';
    }
  }

  if (brandResult) {
    renderBrand(BRAND_DATA[0]);
    if (brandSearch) {
      brandSearch.addEventListener("input", function () {
        lookupBrand(brandSearch.value);
      });
    }
    brandPills.forEach(function (pill) {
      pill.addEventListener("click", function () {
        var key = pill.getAttribute("data-brand") || "xiaomi";
        var target = BRAND_DATA.find(function (b) { return b.key === key; });
        if (target) {
          renderBrand(target);
          if (brandSearch) brandSearch.value = "";
          var checker = document.getElementById("brand-checker");
          if (checker && pill.closest("#brand-strip")) {
            checker.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }
      });
    });
  }

  // Smooth Animated Accordions + Search/Filter on Problems page
  var problemItems = Array.prototype.slice.call(
    document.querySelectorAll("details.item[data-category]")
  );

  function animateDetails(details, expand) {
    var wrap = details.querySelector(".body-wrap");
    if (!wrap || prefersReduced) {
      details.open = expand;
      return;
    }
    if (details._animating) return;
    details._animating = true;
    var finished = false;

    function finish() {
      if (finished) return;
      finished = true;
      if (!expand) details.open = false;
      wrap.style.height = "";
      wrap.style.opacity = "";
      details._animating = false;
    }

    if (expand) {
      details.open = true;
      var targetH = wrap.scrollHeight;
      wrap.style.height = "0px";
      wrap.style.opacity = "0";
      void wrap.offsetHeight;
      wrap.style.height = targetH + "px";
      wrap.style.opacity = "1";
    } else {
      var startH = wrap.scrollHeight;
      wrap.style.height = startH + "px";
      wrap.style.opacity = "1";
      void wrap.offsetHeight;
      wrap.style.height = "0px";
      wrap.style.opacity = "0";
    }
    wrap.addEventListener("transitionend", finish, { once: true });
    setTimeout(finish, 360);
  }

  problemItems.forEach(function (details) {
    var summary = details.querySelector("summary");
    if (!summary) return;
    summary.addEventListener("click", function (ev) {
      ev.preventDefault();
      animateDetails(details, !details.open);
    });
  });

  var problemSearch = document.getElementById("problem-search");
  var filterChips = document.querySelectorAll(".chip[data-filter]");
  var matchCountEl = document.getElementById("problem-count");
  var emptyStateEl = document.getElementById("problem-empty");
  var toggleAllBtn = document.getElementById("toggle-all-problems");
  var activeFilter = "all";

  function filterProblems() {
    if (!problemItems.length) return;
    var q = problemSearch ? problemSearch.value.trim().toLowerCase() : "";
    var visibleCount = 0;

    problemItems.forEach(function (item) {
      var cat = (item.getAttribute("data-category") || "").toLowerCase();
      var text = item.textContent.toLowerCase();
      var catMatch = activeFilter === "all" || cat.indexOf(activeFilter) !== -1;
      var qMatch = !q || text.indexOf(q) !== -1;
      var show = catMatch && qMatch;
      item.style.display = show ? "" : "none";
      if (show) visibleCount += 1;
    });

    if (matchCountEl) {
      matchCountEl.textContent =
        "Showing " + visibleCount + " of " + problemItems.length + " fixes";
    }
    if (emptyStateEl) {
      emptyStateEl.classList.toggle("visible", visibleCount === 0);
    }
  }

  if (problemSearch) {
    problemSearch.addEventListener("input", filterProblems);
  }

  filterChips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      activeFilter = (chip.getAttribute("data-filter") || "all").toLowerCase();
      filterChips.forEach(function (c) {
        c.setAttribute("aria-pressed", c === chip ? "true" : "false");
      });
      filterProblems();
    });
  });

  if (toggleAllBtn && problemItems.length) {
    var allExpanded = false;
    toggleAllBtn.addEventListener("click", function () {
      allExpanded = !allExpanded;
      problemItems.forEach(function (item) {
        if (item.style.display !== "none") {
          item.open = allExpanded;
        }
      });
      toggleAllBtn.textContent = allExpanded ? "Collapse all" : "Expand all";
      showToast(allExpanded ? "Expanded all items" : "Collapsed all items");
    });
  }

  filterProblems();

  // Keyboard shortcuts: "/" focuses search, Escape closes menu / clears search
  document.addEventListener("keydown", function (ev) {
    var tag = document.activeElement ? document.activeElement.tagName : "";
    if (ev.key === "Escape") {
      setMenuOpen(false);
      if (problemSearch && document.activeElement === problemSearch && problemSearch.value) {
        problemSearch.value = "";
        filterProblems();
      }
      return;
    }
    if (
      ev.key === "/" &&
      problemSearch &&
      tag !== "INPUT" &&
      tag !== "TEXTAREA" &&
      !ev.ctrlKey &&
      !ev.metaKey
    ) {
      ev.preventDefault();
      problemSearch.focus();
      showToast("Search focused — press Esc to clear");
    }
  });

  // Stages Page: jump pills & active stage highlight
  var stagePills = document.querySelectorAll(".stage-pill[data-stage]");
  var stageCards = document.querySelectorAll(".stage[id]");
  if (stagePills.length && stageCards.length) {
    stagePills.forEach(function (pill) {
      pill.addEventListener("click", function () {
        var targetId = pill.getAttribute("data-stage");
        stagePills.forEach(function (p) {
          p.classList.toggle("active", p === pill);
        });
        stageCards.forEach(function (card) {
          card.classList.toggle("active", card.id === targetId);
        });
        var target = document.getElementById(targetId);
        if (target) {
          target.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      });
    });
    stageCards.forEach(function (card) {
      card.addEventListener("click", function () {
        stageCards.forEach(function (c) {
          c.classList.toggle("active", c === card);
        });
        stagePills.forEach(function (p) {
          p.classList.toggle("active", p.getAttribute("data-stage") === card.id);
        });
      });
    });
  }

  // Regional language quick toggle (EN / Hindi / Hinglish) synced with REGIONAL_GLOSSARY.md
  var LANG_KEY = "pci-lang";
  var GLOSSARY_TEXT = {
    en: {
      label: "English",
      mockSafe: "Ads & Telemetry",
      mockRec: "Optional OEM Apps",
      mockStop: "Locked Always",
      safe: "Safe — ads, telemetry, and spam apps only",
      rec: "Recommended — optional apps; remove only if unused",
      stop: "Protected — never touch UPI, banks, calls, or OS",
      backupLabel: "Backup & Undo:",
      backup: "Backup saved — restore any app anytime",
      usbLabel: "After cleanup:",
      usbOff: "Turn off USB Debugging when finished"
    },
    hi: {
      label: "हिंदी",
      mockSafe: "विज्ञापन और स्पैम",
      mockRec: "वैकल्पिक ऐप्स",
      mockStop: "हमेशा सुरक्षित",
      safe: "सुरक्षित — सिर्फ़ विज्ञापन और स्पैम ऐप्स",
      rec: "सुझाया गया — अगर इस्तेमाल नहीं करते तो हटाएँ",
      stop: "बिल्कुल नहीं छुएँगे (UPI, बैंक, कॉल, OS)",
      backupLabel: "बैकअप और अनडू:",
      backup: "बैकअप सेव होगा — कभी भी वापस ला सकते हैं",
      usbLabel: "काम के बाद:",
      usbOff: "काम खत्म होने पर USB Debugging बंद करें"
    },
    hinglish: {
      label: "Hinglish",
      mockSafe: "Ads & Spam",
      mockRec: "Optional Apps",
      mockStop: "Kabhi Mat Chhuyein",
      safe: "Surakshit — sirf ads aur spam apps",
      rec: "Sujhavit — agar use nahi karte toh hatayein",
      stop: "Bilkul nahi chhuyenge (UPI, bank, calls, OS)",
      backupLabel: "Backup & Undo:",
      backup: "Backup save hoga — kabhi bhi wapas la sakte hain",
      usbLabel: "Kaam ke baad:",
      usbOff: "Kaam khatam hone par USB Debugging band karein"
    }
  };

  var langBtns = document.querySelectorAll(".lang-btn[data-lang]");
  var i18nNodes = document.querySelectorAll("[data-i18n]");

  function applyLang(langKey, notify) {
    var lang = GLOSSARY_TEXT[langKey] ? langKey : "en";
    var dict = GLOSSARY_TEXT[lang];
    i18nNodes.forEach(function (node) {
      var k = node.getAttribute("data-i18n");
      if (k && dict[k]) {
        node.textContent = dict[k];
      }
    });
    langBtns.forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute("data-lang") === lang ? "true" : "false");
    });
    if (notify) {
      showToast("Safety guide: " + dict.label);
    }
  }

  if (langBtns.length) {
    var savedLang = "en";
    try {
      var rawLang = localStorage.getItem(LANG_KEY);
      if (rawLang && GLOSSARY_TEXT[rawLang]) savedLang = rawLang;
    } catch (_) {}
    applyLang(savedLang, false);

    langBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-lang") || "en";
        try {
          localStorage.setItem(LANG_KEY, next);
        } catch (_) {}
        applyLang(next, true);
      });
    });
  }

  // Dev Page: auto-attach Copy buttons to standalone code blocks
  document.querySelectorAll("pre.copyable").forEach(function (pre) {
    var wrapper = document.createElement("div");
    wrapper.className = "pre-wrap";
    pre.parentNode.insertBefore(wrapper, pre);
    wrapper.appendChild(pre);

    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-ghost btn-sm pre-copy-btn";
    btn.textContent = "Copy";
    btn.addEventListener("click", function () {
      copyText(pre.textContent, btn, "Snippet");
    });
    wrapper.appendChild(btn);
  });
})();

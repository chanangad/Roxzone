const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "cs", label: "Čeština" },
  { code: "da", label: "Dansk" },
  { code: "de", label: "Deutsch" },
  { code: "el", label: "Ελληνικά" },
  { code: "es", label: "Español" },
  { code: "fi", label: "Suomi" },
  { code: "fr", label: "Français" },
  { code: "hr", label: "Hrvatski" },
  { code: "hu", label: "Magyar" },
  { code: "id", label: "Bahasa Indonesia" },
  { code: "it", label: "Italiano" },
  { code: "ko", label: "한국어" },
  { code: "ms", label: "Bahasa Melayu" },
  { code: "nl", label: "Nederlands" },
  { code: "no", label: "Norsk" },
  { code: "ja", label: "日本語" },
  { code: "pl", label: "Polski" },
  // Google Translate exposes Portuguese as a single language code.
  { code: "pt-BR", label: "Português (Brasil)", translateCode: "pt" },
  { code: "pt-PT", label: "Português (Portugal)", translateCode: "pt" },
  { code: "ru", label: "Русский" },
  { code: "sk", label: "Slovenčina" },
  { code: "sl", label: "Slovenščina" },
  { code: "sv", label: "Svenska" },
  { code: "th", label: "ไทย" },
  { code: "he", label: "עברית", translateCode: "iw" },
  { code: "zh-CN", label: "简体中文" },
  { code: "zh-TW", label: "繁體中文" }
];

const STORAGE_KEY = "roxzone-lang";
const GOOGLE_LANG_CODES = LANGUAGES
  .filter((l) => l.code !== "en")
  .map((l) => l.translateCode || l.code)
  .filter((code, index, allCodes) => allCodes.indexOf(code) === index);

function getLangMeta(code) {
  return LANGUAGES.find((l) => l.code === code) || LANGUAGES[0];
}

// Some articles are written in another language as well, each at its own
// address (/de/blog/...). Such a page says so on <html data-native-lang>, and
// both versions list each other in <link rel="alternate" hreflang>. On a page
// in its own language Google Translate stays off; picking a language goes to
// the page written in it, or to the English one, which Google can translate.
const NATIVE_LANG = document.documentElement.getAttribute("data-native-lang") || "";

function ownPage(code) {
  const link = document.querySelector(`link[rel="alternate"][hreflang="${code}"]`);
  if (!link) return "";
  // The path only, so a local preview stays local.
  const path = new URL(link.href, window.location.href).pathname;
  return path === window.location.pathname ? "" : path;
}

function shownLang() {
  return NATIVE_LANG || getStoredLang();
}

function isLang(code) {
  return Boolean(code) && LANGUAGES.some((l) => l.code === code);
}

// The choice is kept twice: in localStorage (read directly by app.js, the
// guide glossary and the /me pages) and in a cookie for the whole roxzone.app
// domain. Shared result pages live on a.roxzone.app, another origin with its
// own empty localStorage; the cookie is what carries the choice there, and
// back. Where the two disagree the cookie is newer, so it wins.
function readLangCookie() {
  try {
    const m = document.cookie.match(/(?:^|;\s*)roxzone-lang=([^;]*)/);
    return m ? decodeURIComponent(m[1]) : "";
  } catch (e) {
    return "";
  }
}

function writeLangCookie(code) {
  try {
    const host = window.location.hostname;
    let cookie = `${STORAGE_KEY}=${encodeURIComponent(code)}; path=/; max-age=31536000; SameSite=Lax`;
    if (host === "roxzone.app" || host.endsWith(".roxzone.app")) cookie += "; domain=.roxzone.app";
    if (window.location.protocol === "https:") cookie += "; Secure";
    document.cookie = cookie;
  } catch (e) {
    // ignore
  }
}

function readLocalLang() {
  try {
    return localStorage.getItem(STORAGE_KEY) || "";
  } catch (e) {
    return "";
  }
}

function getStoredLang() {
  const cookie = readLangCookie();
  if (isLang(cookie)) return cookie;
  const local = readLocalLang();
  if (isLang(local)) return local;
  return "en";
}

function storeLang(code) {
  // English is saved too, not just cleared: nothing saved means "never
  // chose", and a first visit with nothing saved follows the phone.
  try {
    localStorage.setItem(STORAGE_KEY, code);
  } catch (e) {
    // ignore
  }
  writeLangCookie(code);
  // Pages with their own word lists (the result page, the /me pages) redo
  // them on this; the pill click alone comes before the save on some pages.
  try {
    document.dispatchEvent(new CustomEvent("roxzone-lang", { detail: code }));
  } catch (e) {
    // ignore
  }
}

// One browser language tag ("pt-BR", "zh-Hant-HK", "nb") to a picker code,
// or "" when the picker doesn't offer it. Same choices as the worker's
// pickLoginLang, so the page and the emails land on the same variant.
function matchLang(tag) {
  const lower = String(tag || "").toLowerCase().replace(/_/g, "-");
  const exact = LANGUAGES.find((l) => l.code.toLowerCase() === lower);
  if (exact) return exact.code;
  const base = lower.split("-")[0];
  if (base === "pt") return "pt-BR";
  if (base === "zh") return /hant|tw|hk|mo/.test(lower) ? "zh-TW" : "zh-CN";
  if (base === "nb" || base === "nn") return "no";
  if (base === "iw") return "he";
  if (base === "in") return "id";
  const meta = LANGUAGES.find((l) => l.code === base);
  return meta ? meta.code : "";
}

// The first language in the visitor's own list that the picker offers. A
// list that puts English first (or before any offered language) stays English.
function detectLang() {
  const prefs = navigator.languages && navigator.languages.length
    ? navigator.languages
    : [navigator.language];
  for (const tag of prefs) {
    const code = matchLang(tag);
    if (code) return code;
  }
  return "en";
}

// First visit, no language chosen yet: start in the phone's language when
// the picker offers it. In-app browsers (Instagram, TikTok) report the phone's
// language and, unlike Chrome, offer no translate bar, so without this a
// visitor from a reel reads English. Saved as if picked, so the checkout, the
// guide's watch labels, the /me pages and shared results all follow it, and
// choosing English afterwards sticks. Nothing is saved for English. When
// nothing can be saved, getStoredLang() still says English: a choice that
// can't be kept must not trap anyone in a translation they can't switch off.
//
// A choice made before the cookie existed lives in localStorage only; copying
// it across here is what lets an existing reader's shared results follow it.
(function startInVisitorLanguage() {
  const cookie = readLangCookie();
  const local = readLocalLang();
  let code = isLang(cookie) ? cookie : isLang(local) ? local : "";
  const chosen = Boolean(code);
  if (!code) code = detectLang();
  if (code === "en") {
    // Google translates any page that finds its googtrans cookie, whatever
    // the picker says. One left over from another roxzone.app page would
    // translate an English reader's result; drop it before Google loads.
    if (/(?:^|;\s*)googtrans=/.test(document.cookie)) clearGoogleTranslateCookie();
    if (!chosen) return;
  }
  if (cookie !== code) writeLangCookie(code);
  if (local !== code) {
    try {
      localStorage.setItem(STORAGE_KEY, code);
    } catch (e) {
      // ignore
    }
  }
})();

// A reader who already uses the site in a language this article is written in
// gets that version instead of a machine translation of the English one. Only
// from the English page, so nobody is ever sent back and forth.
(function openOwnVersion() {
  if (NATIVE_LANG) return;
  const code = getStoredLang();
  const path = code === "en" ? "" : ownPage(code);
  if (path) window.location.replace(path + window.location.search + window.location.hash);
})();

function findGoogleSelect() {
  return document.querySelector("select.goog-te-combo");
}

function waitFor(predicate, timeoutMs) {
  return new Promise((resolve, reject) => {
    const start = Date.now();
    (function check() {
      const value = predicate();
      if (value) return resolve(value);
      if (Date.now() - start > timeoutMs) return reject(new Error("timeout"));
      setTimeout(check, 80);
    })();
  });
}

async function applyLanguage(code) {
  const meta = getLangMeta(code);
  const targetCode = code === "en" ? "" : meta.translateCode || meta.code;
  let select;
  try {
    // Google adds its <select> before filling in the languages; setting the
    // value on the empty list does nothing, and the page stays English.
    // Without a googtrans cookie (a first visit) nothing else starts it.
    select = await waitFor(() => {
      const s = findGoogleSelect();
      if (!s) return null;
      if (!targetCode) return s;
      return Array.prototype.some.call(s.options, (o) => o.value === targetCode) ? s : null;
    }, 8000);
  } catch (err) {
    return;
  }
  if (select.value === targetCode) {
    // Google's widget pre-selects the language from its googtrans cookie,
    // but on some page loads it never starts the translation. A change
    // event with the same value is ignored, so step through "" first.
    // Nothing to do when the page already shows a translation.
    const cls = document.documentElement.classList;
    if ((cls.contains("translated-ltr") || cls.contains("translated-rtl")) && document.querySelector("font[style]")) return;
    select.value = "";
    select.dispatchEvent(new Event("change", { bubbles: true }));
    await new Promise((resolve) => setTimeout(resolve, 1200));
  }
  select.value = targetCode;
  select.dispatchEvent(new Event("change", { bubbles: true }));
}

function clearGoogleTranslateCookie() {
  const host = window.location.hostname;
  const candidates = ["", host, "." + host];
  if (host && host.includes(".")) {
    candidates.push("." + host.split(".").slice(-2).join("."));
  }
  candidates.forEach((domain) => {
    let cookie = "googtrans=; path=/; max-age=0";
    if (domain) cookie += `; domain=${domain}`;
    document.cookie = cookie;
  });
}

function setLang(code) {
  const previous = getStoredLang();
  storeLang(code);
  const path = ownPage(code) || (NATIVE_LANG ? ownPage("en") || "/" : "");
  if (path) {
    if (code === "en") clearGoogleTranslateCookie();
    window.location.assign(path);
    return;
  }
  updatePickerSelection(code);
  if (code === "en" && previous !== "en") {
    // Google's TranslateElement sets a googtrans cookie on change events,
    // which would auto-re-translate on reload. Clear it before reloading.
    clearGoogleTranslateCookie();
    window.location.reload();
    return;
  }
  applyLanguage(code);
}

function updatePickerSelection(code) {
  document.querySelectorAll(".lang-pill").forEach((pill) => {
    pill.classList.toggle("lang-pill--active", pill.dataset.lang === code);
  });
  const label = document.querySelector("[data-lang-current]");
  if (label) {
    const meta = getLangMeta(code);
    label.textContent = meta.label;
  }
}

function googleTranslateElementInit() {
  // eslint-disable-next-line no-undef
  new google.translate.TranslateElement(
    {
      pageLanguage: "en",
      includedLanguages: GOOGLE_LANG_CODES.join(","),
      autoDisplay: false
    },
    "google_translate_element"
  );
  const stored = getStoredLang();
  if (stored !== "en") {
    applyLanguage(stored);
  }
}
window.googleTranslateElementInit = googleTranslateElementInit;

function buildLangPicker() {
  const root = document.querySelector("[data-lang-picker]");
  if (!root) return;

  const current = shownLang();
  const currentMeta = getLangMeta(current);

  const button = document.createElement("button");
  button.type = "button";
  button.className = "lang-button notranslate";
  button.setAttribute("translate", "no");
  button.setAttribute("aria-haspopup", "true");
  button.setAttribute("aria-expanded", "false");
  button.setAttribute("aria-label", "Select language");
  button.innerHTML = `
    <svg class="lang-button__icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="10"></circle>
      <line x1="2" y1="12" x2="22" y2="12"></line>
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>
    </svg>
    <span class="lang-button__label" data-lang-current>${currentMeta.label}</span>
    <svg class="lang-button__chevron" viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <polyline points="6 9 12 15 18 9"></polyline>
    </svg>
  `;

  const panel = document.createElement("div");
  panel.className = "lang-panel notranslate";
  panel.setAttribute("translate", "no");
  panel.setAttribute("role", "menu");
  panel.hidden = true;

  LANGUAGES.forEach(({ code, label }) => {
    const pill = document.createElement("button");
    pill.type = "button";
    pill.className = "lang-pill" + (code === current ? " lang-pill--active" : "");
    pill.textContent = label;
    pill.dataset.lang = code;
    pill.setAttribute("role", "menuitem");
    pill.addEventListener("click", () => {
      panel.hidden = true;
      button.setAttribute("aria-expanded", "false");
      if (code === shownLang()) return;
      setLang(code);
    });
    panel.appendChild(pill);
  });

  button.addEventListener("click", (event) => {
    event.stopPropagation();
    const willOpen = panel.hidden;
    panel.hidden = !willOpen;
    button.setAttribute("aria-expanded", willOpen ? "true" : "false");
    // On a phone the list scrolls; open it with the current language in view.
    if (willOpen) {
      const active = panel.querySelector(".lang-pill--active");
      if (active && panel.scrollHeight > panel.clientHeight) {
        panel.scrollTop = active.offsetTop - panel.clientHeight / 2 + active.offsetHeight / 2;
      }
    }
  });

  document.addEventListener("click", (event) => {
    if (!root.contains(event.target)) {
      panel.hidden = true;
      button.setAttribute("aria-expanded", "false");
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) {
      panel.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
  });

  // On phones an invisible layer behind the open list (styles.css, and
  // page_chrome.js in the worker), so a tap outside closes the list instead
  // of also landing on whatever is underneath it. CSS shows it only while the
  // panel is open, and only at phone widths; elsewhere it stays display:none.
  const scrim = document.createElement("div");
  scrim.className = "lang-scrim";
  scrim.setAttribute("aria-hidden", "true");
  scrim.addEventListener("click", (event) => {
    event.stopPropagation();
    panel.hidden = true;
    button.setAttribute("aria-expanded", "false");
  });

  root.appendChild(button);
  root.appendChild(panel);
  root.appendChild(scrim);
}

function injectGoogleTranslate() {
  if (document.getElementById("google_translate_script")) return;
  if (!document.getElementById("google_translate_element")) {
    const host = document.createElement("div");
    host.id = "google_translate_element";
    host.setAttribute("aria-hidden", "true");
    document.body.appendChild(host);
  }

  const script = document.createElement("script");
  script.id = "google_translate_script";
  script.src =
    "https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit";
  script.async = true;
  document.body.appendChild(script);
}

// Google translates the tab title as one string and, in a short title,
// transliterates the brand: "ROXZONE | Guide" became "רוקסון | מדריך" in
// Hebrew. The title can't carry a notranslate node, so after each pass put
// back the segment that is the brand alone ("Home | ROXZONE" and the like).
// The text node itself is edited, never replaced, so Google can still
// restore the English title on its own. Bounded so a re-translation of the
// fixed title can never loop.
const TITLE_BRAND = "ROXZONE";
function guardTitleBrand() {
  const el = document.querySelector("title");
  if (!el || el.textContent.indexOf(TITLE_BRAND) < 0) return;
  const origParts = el.textContent.split("|").map((s) => s.trim());
  if (origParts.indexOf(TITLE_BRAND) < 0) return;
  let fixes = 0;
  new MutationObserver(() => {
    const node = el.firstChild;
    if (!node || node.nodeType !== 3) return;
    const now = node.nodeValue;
    if (now.indexOf(TITLE_BRAND) >= 0 || fixes >= 5) return;
    const parts = now.split("|").map((s) => s.trim());
    if (parts.length !== origParts.length) return;
    fixes += 1;
    node.nodeValue = parts.map((p, i) => (origParts[i] === TITLE_BRAND ? TITLE_BRAND : p)).join(" | ");
  }).observe(el, { childList: true, characterData: true, subtree: true });
}

document.addEventListener("DOMContentLoaded", () => {
  guardTitleBrand();
  buildLangPicker();
  if (!NATIVE_LANG) injectGoogleTranslate();
});

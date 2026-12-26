/* Embed: <script src="https://chat.example.com/widget.js" data-title="..." data-lang="fa" defer></script> */
(() => {
  "use strict";
  const script = document.currentScript;
  if (!script || window.__siteChatLoaded) return;
  window.__siteChatLoaded = true;

  const api = new URL("api/chat", script.src).href;
  const lang = script.dataset.lang === "en" ? "en" : "fa";
  const t = {
    fa: {
      title: "پشتیبانی فروشگاه", open: "باز کردن چت", close: "بستن چت", send: "ارسال",
      placeholder: "سؤالتان را بنویسید…", hello: "سلام! درباره محصولات، ارسال یا مرجوعی بپرسید.",
      typing: "در حال نوشتن…", error: "الان نمی‌توانم پاسخ بدهم. کمی بعد دوباره تلاش کنید.",
      busy: "پیام‌ها زیاد است. یک دقیقه دیگر دوباره بپرسید.",
      out: "ناموجود",
    },
    en: {
      title: "Shop assistant", open: "Open chat", close: "Close chat", send: "Send",
      placeholder: "Type your question…", hello: "Hi! Ask about products, shipping or returns.",
      typing: "Typing…", error: "I can't answer right now. Please try again shortly.",
      busy: "Too many messages. Please try again in a minute.",
      out: "Out of stock",
    },
  }[lang];
  const color = /^#[0-9a-f]{6}$/i.test(script.dataset.color || "") ? script.dataset.color : "#1f5d4c";

  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };

  const host = el("div");
  const root = host.attachShadow({ mode: "open" }); // the shop's CSS and ours never collide
  host.style.setProperty("--accent", color);
  root.append(el("style", { textContent: `
    :host { all: initial; }
    * { box-sizing: border-box; font-family: Vazirmatn, Tahoma, system-ui, sans-serif; }
    .toggle { position: fixed; inset-block-end: 20px; inset-inline-end: 20px; z-index: 2147483000;
      width: 56px; height: 56px; border: 0; border-radius: 50%; background: var(--accent);
      color: #fff; cursor: pointer; box-shadow: 0 4px 14px rgb(0 0 0 / .25); }
    .toggle svg { width: 26px; height: 26px; }
    .panel { position: fixed; inset-block-end: 88px; inset-inline-end: 20px; z-index: 2147483000;
      width: min(370px, calc(100vw - 32px)); height: min(540px, calc(100dvh - 110px));
      display: flex; flex-direction: column; overflow: hidden; background: #fff; color: #1c2321;
      border: 1px solid #d9dfdc; border-radius: 14px; box-shadow: 0 12px 36px rgb(0 0 0 / .2); }
    .panel[hidden] { display: none; }
    header { padding: 14px 16px; background: var(--accent); color: #fff; font-size: 15px; font-weight: 700; }
    .log { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
    .msg { max-width: 86%; padding: 9px 12px; border-radius: 12px; font-size: 14px; line-height: 1.75;
      white-space: pre-wrap; overflow-wrap: anywhere; background: #eef2f0; align-self: flex-start; }
    .msg.user { background: var(--accent); color: #fff; align-self: flex-end; }
    .msg.pending { color: #5b6662; }
    .sources, .chips { display: flex; flex-direction: column; gap: 6px; max-width: 86%; }
    .chips { flex-flow: row wrap; max-width: 100%; }
    .card { display: flex; justify-content: space-between; gap: 10px; padding: 8px 12px; font-size: 13px;
      line-height: 1.6; border: 1px solid #d9dfdc; border-radius: 10px; color: #1c2321; text-decoration: none; }
    .card:hover, .chip:hover { border-color: var(--accent); }
    .price { white-space: nowrap; font-weight: 700; }
    .chip { padding: 6px 11px; font-size: 13px; background: #fff; color: #1c2321;
      border: 1px solid #c4cdc9; border-radius: 16px; cursor: pointer; }
    form { display: flex; gap: 8px; padding: 10px; border-top: 1px solid #d9dfdc; }
    input { flex: 1; min-width: 0; padding: 10px 12px; font-size: 16px; color: inherit; background: #fff;
      border: 1px solid #c4cdc9; border-radius: 10px; }
    form button { padding: 0 16px; font-size: 14px; border: 0; border-radius: 10px;
      background: var(--accent); color: #fff; cursor: pointer; }
    form button:disabled { opacity: .5; cursor: default; }
    :focus-visible { outline: 3px solid #e0a030; outline-offset: 2px; }
  ` }));

  const wrap = el("div", { dir: lang === "fa" ? "rtl" : "ltr", lang });
  const toggle = el("button", { className: "toggle", type: "button", ariaLabel: t.open, ariaExpanded: "false" });
  toggle.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>';
  const log = el("div", { className: "log", role: "log", ariaLive: "polite" });
  const input = el("input", { placeholder: t.placeholder, maxLength: 1000, ariaLabel: t.placeholder, autocomplete: "off" });
  const send = el("button", { type: "submit", textContent: t.send });
  const form = el("form", {}, input, send);
  const title = script.dataset.title || t.title;
  const panel = el("section", { className: "panel", hidden: true, role: "dialog", ariaLabel: title },
    el("header", { textContent: title }), log, form);
  wrap.append(panel, toggle);
  root.append(wrap);

  const scroll = () => { log.scrollTop = log.scrollHeight; };
  // textContent everywhere: model output and page titles are never parsed as HTML.
  const bubble = (text, cls = "") => {
    const node = el("div", { className: `msg ${cls}`, textContent: text });
    log.append(node);
    scroll();
    return node;
  };
  const formatPrice = (p) => {
    const value = Number(p.price);
    if (!p.price || Number.isNaN(value)) return "";
    if (lang === "en" && /^[A-Z]{3}$/.test(p.currency || "")) {
      const digits = Number.isInteger(value) ? 0 : 2;
      return value.toLocaleString("en-US", { style: "currency", currency: p.currency, minimumFractionDigits: digits, maximumFractionDigits: digits });
    }
    const amount = value.toLocaleString(lang === "fa" ? "fa-IR" : "en-US");
    const unit = lang === "fa" ? ({ IRR: "ریال", IRT: "تومان" }[p.currency] || p.currency) : p.currency;
    return `${amount} ${unit}`;
  };
  const showSources = (items) => {
    const cards = items.filter((s) => /^https?:\/\//.test(s.url)).map((s) => {
      const p = s.product;
      const card = el("a", { className: "card", href: s.url, target: "_blank", rel: "noopener" },
        el("span", { textContent: (p && p.name) || s.title }));
      const label = p && (p.availability === "OutOfStock" ? t.out : formatPrice(p));
      if (label) card.append(el("span", { className: "price", textContent: label }));
      return card;
    });
    if (cards.length) log.append(el("div", { className: "sources" }, ...cards));
    scroll();
  };

  // The conversation follows the visitor from page to page and ends with the browser tab.
  const storeKey = "site-chat";
  let saved = { id: null, items: [] };
  const remember = (item) => {
    saved.items = [...saved.items, item].slice(-30);
    try { sessionStorage.setItem(storeKey, JSON.stringify(saved)); } catch { /* storage is blocked */ }
  };
  let sessionId = null;
  let busy = false;

  async function ask(question) {
    if (busy || !question.trim()) return;
    busy = send.disabled = true;
    log.querySelector(".chips")?.remove();
    bubble(question, "user");
    remember({ user: question });
    const reply = bubble(t.typing, "pending");
    let text = "";
    let sources = [];
    let failed = false;
    const fail = (message) => {
      failed = true;
      reply.classList.remove("pending");
      reply.textContent = text ? `${text}\n${message}` : message;
    };
    const handle = (event) => {
      if (event.type === "session") saved.id = sessionId = event.session_id;
      else if (event.type === "text") {
        text += event.text;
        reply.classList.remove("pending");
        reply.textContent = text;
        scroll();
      } else if (event.type === "sources") showSources(sources = event.items);
      else if (event.type === "error") fail(event.message === "busy" ? t.busy : t.error);
    };
    try {
      const response = await fetch(api, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, session_id: sessionId }),
      });
      if (!response.ok) {
        fail(response.status === 429 ? t.busy : t.error);
        return;
      }
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += value;
        const parts = buffer.split("\n\n");
        buffer = parts.pop();
        for (const part of parts) if (part.startsWith("data: ")) handle(JSON.parse(part.slice(6)));
      }
      if (!text && reply.classList.contains("pending")) fail(t.error);
    } catch {
      fail(t.error);
    } finally {
      if (text && !failed) remember({ bot: text, sources });
      busy = send.disabled = false;
      scroll();
    }
  }

  const setOpen = (open) => {
    panel.hidden = !open;
    scroll();
    toggle.ariaExpanded = String(open);
    toggle.ariaLabel = open ? t.close : t.open;
    (open ? input : toggle).focus();
  };
  toggle.addEventListener("click", () => setOpen(panel.hidden));
  wrap.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) setOpen(false); });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (busy) return;
    const question = input.value;
    input.value = "";
    ask(question);
  });

  bubble(script.dataset.greeting || t.hello);
  const suggestions = (script.dataset.suggestions || "").split("|").map((s) => s.trim()).filter(Boolean);
  try { saved = JSON.parse(sessionStorage.getItem(storeKey)) || saved; } catch { /* start fresh */ }
  if (saved.items.length) {
    sessionId = saved.id;
    for (const item of saved.items) {
      bubble(item.user || item.bot, item.user ? "user" : "");
      if (item.sources) showSources(item.sources);
    }
  } else if (suggestions.length) {
    log.append(el("div", { className: "chips" }, ...suggestions.map((s) => {
      const chip = el("button", { className: "chip", type: "button", textContent: s });
      chip.addEventListener("click", () => ask(s));
      return chip;
    })));
  }
  const mount = () => document.body.append(host);
  if (document.body) mount(); else addEventListener("DOMContentLoaded", mount);
})();

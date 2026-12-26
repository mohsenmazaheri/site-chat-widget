/* Embed: <script src="http://localhost:8020/chat.js" data-title="Shop assistant" defer></script> */
(() => {
  "use strict";
  const script = document.currentScript;
  if (!script || window.__localShopChat) return;
  window.__localShopChat = true;

  const { title = "Shop assistant", contact = "", starters = "" } = script.dataset;
  const color = /^#[0-9a-f]{6}$/i.test(script.dataset.color || "") ? script.dataset.color : "#0f766e";
  // {id} is the product's id; on the demo page every product has an anchor.
  const productUrl = script.dataset.productUrl || "#{id}";
  const greeting = script.dataset.greeting ||
    "Hello! I am the shop's automatic assistant. Ask me about products, prices, delivery or returns.";
  const errors = {
    offline: "The local model is not running. Start Ollama and try again.",
    failed: "I could not answer just now. Please try again.",
  };

  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };

  const host = el("div");
  const root = host.attachShadow({ mode: "open" }); // the shop's CSS and ours never collide
  host.style.setProperty("--primary", color);
  root.append(el("style", { textContent: `
    :host { all: initial; }
    * { box-sizing: border-box; font-family: system-ui, "Segoe UI", sans-serif; }
    button { cursor: pointer; font-size: 14px; }
    .launcher { position: fixed; bottom: 20px; right: 20px; z-index: 2147483000; width: 56px; height: 56px;
      border: 0; border-radius: 50%; background: var(--primary); color: #fff; box-shadow: 0 4px 14px rgb(0 0 0 / .25); }
    svg { width: 26px; height: 26px; vertical-align: middle; }
    .panel { position: fixed; bottom: 88px; right: 20px; z-index: 2147483000; display: flex; flex-direction: column;
      width: min(390px, calc(100vw - 32px)); height: min(640px, calc(100dvh - 108px)); overflow: hidden;
      background: #fff; color: #1c2321; border: 1px solid #e4e7e5; border-radius: 16px; box-shadow: 0 12px 36px rgb(0 0 0 / .2); }
    .panel[hidden] { display: none; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 8px; min-height: 54px;
      padding: 8px 16px; border-bottom: 1px solid #e4e7e5; font-size: 16px; font-weight: 700; }
    .log { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; }
    .msg { max-width: 88%; padding: 9px 13px; border-radius: 16px; font-size: 14px; line-height: 1.55;
      overflow-wrap: anywhere; background: #f0f2f1; align-self: flex-start; }
    .msg.own { background: var(--primary); color: #fff; align-self: flex-end; }
    .msg p, .msg ul { margin: 0; } .msg ul { padding-left: 18px; } .msg > * + * { margin-top: 6px; }
    .status, .note { margin: 0; color: #5b6461; font-size: 13px; } .note { font-size: 12px; line-height: 1.45; }
    .cards, .starters { display: flex; flex-direction: column; gap: 8px; align-items: flex-start; }
    .card { display: flex; align-items: center; gap: 12px; width: 88%; padding: 8px; border: 1px solid #e4e7e5;
      border-radius: 12px; color: inherit; text-decoration: none; font-size: 14px; line-height: 1.35; }
    .card img { width: 56px; height: 56px; border-radius: 8px; object-fit: cover; }
    .card strong, .card small { display: block; margin-top: 2px; } .card small { color: #5b6461; }
    .pill { padding: 7px 13px; border: 1px solid var(--primary); border-radius: 18px; background: #fff; color: #1c2321; text-align: left; }
    .plain { padding: 7px 12px; border: 1px solid #cfd5d2; border-radius: 10px; background: #fff; color: #1c2321;
      font-size: 14px; font-weight: 400; text-decoration: none; }
    .card:hover, .plain:hover { border-color: var(--primary); } .pill:hover { background: #eef7f5; }
    footer { display: flex; flex-direction: column; align-items: flex-start; gap: 8px; padding: 12px; border-top: 1px solid #e4e7e5; }
    form { display: flex; gap: 8px; width: 100%; }
    input { flex: 1; min-width: 0; padding: 10px 12px; font-size: 16px; color: inherit; background: #fff; border: 1px solid #cfd5d2; border-radius: 10px; }
    form button { padding: 0 18px; border: 0; border-radius: 10px; background: var(--primary); color: #fff; }
    button:disabled { opacity: .5; cursor: default; }
    :focus-visible { outline: 3px solid #f2a541; outline-offset: 2px; }
  ` }));

  const launcher = el("button", { className: "launcher", type: "button", ariaLabel: "Open chat", ariaExpanded: "false" });
  launcher.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H9l-5 4z"/></svg>';
  const again = el("button", { className: "plain", type: "button", textContent: "Start over", hidden: true });
  const log = el("div", { className: "log", role: "log", ariaLabel: "Conversation with the assistant", tabIndex: 0 });
  const input = el("input", { placeholder: "Your question", ariaLabel: "Your question", maxLength: 500, autocomplete: "off" });
  const send = el("button", { type: "submit", textContent: "Ask" });
  const form = el("form", {}, input, send);
  const safeContact = /^(https?:|mailto:|tel:|\/)/i.test(contact) ? contact : "";
  const person = () => el("a", { className: "plain", href: safeContact, textContent: "Talk to a person" });
  const panel = el("section", { className: "panel", hidden: true, role: "dialog", ariaLabel: title },
    el("header", {}, el("span", { textContent: title }), again),
    log,
    el("footer", {}, form, el("p", { className: "note",
      textContent: "Answers are written by a computer and can be wrong; the price on the product page counts." })));
  root.append(panel, launcher);

  const scroll = () => { log.scrollTop = log.scrollHeight; };
  const add = (node) => { log.append(node); scroll(); return node; };

  // Bold words, lists and paragraphs become DOM nodes. Model text is never parsed as HTML.
  const inline = (text) => text.split(/\*\*(.+?)\*\*/g).map((s, i) => (i % 2 ? el("b", { textContent: s }) : s));
  const render = (box, text) => {
    const nodes = [];
    for (const line of text.split("\n").map((s) => s.trim()).filter(Boolean)) {
      const item = line.match(/^(?:[-*•]|\d+\.)\s+(.*)/);
      if (!item) nodes.push(el("p", {}, ...inline(line)));
      else {
        if (nodes.at(-1)?.tagName !== "UL") nodes.push(el("ul"));
        nodes.at(-1).append(el("li", {}, ...inline(item[1])));
      }
    }
    box.replaceChildren(...nodes);
  };
  const base = new URL(".", script.src);
  const card = (p) => el("a", { className: "card", href: productUrl.replace("{id}", encodeURIComponent(p.id)) },
    el("img", { src: new URL(p.image, base).href, alt: "" }),
    el("span", {}, p.name, el("strong", { textContent: p.price }),
      ...(p.in_stock ? [] : [el("small", { textContent: "Out of stock" })])));

  let session = null;
  let busy = false;

  async function ask(question) {
    question = question.trim();
    if (busy || !question) return;
    busy = send.disabled = again.disabled = true;
    again.hidden = false;
    log.querySelector(".starters")?.remove();
    add(el("div", { className: "msg own", textContent: question }));
    const status = add(el("p", { className: "status", role: "status", textContent: "The assistant is looking it up…" }));
    let answer = null;
    let text = "";
    let finished = false;
    const fail = (code) => {
      finished = true;
      status.remove();
      add(el("p", { className: "status", role: "alert", textContent: errors[code] || errors.failed }));
      input.value ||= question; // the question is not lost
    };
    const handle = (event) => {
      if (event.type === "session") session = event.session_id;
      else if (event.type === "text") {
        text += event.text;
        if (!answer) status.before(answer = el("div", { className: "msg" }));
        render(answer, text);
        scroll();
      } else if (event.type === "clear") {
        answer?.remove();
        answer = null;
        text = "";
      } else if (event.type === "done") {
        finished = true;
        status.remove();
        if (event.products.length) add(el("div", { className: "cards" }, ...event.products.map(card)));
        if (event.human && safeContact) add(el("div", {}, person()));
      } else if (event.type === "error") fail(event.code);
    };
    try {
      const response = await fetch(new URL("api/chat", base), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: question, session_id: session }),
      });
      if (!response.ok) throw new Error(String(response.status));
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        const parts = (buffer + value).split("\n\n");
        buffer = parts.pop();
        for (const part of parts) if (part.startsWith("data: ")) handle(JSON.parse(part.slice(6)));
      }
      if (!finished) fail("failed");
    } catch {
      if (!finished) fail("failed");
    } finally {
      busy = send.disabled = again.disabled = false;
    }
  }

  function start() {
    session = null;
    again.hidden = true;
    log.replaceChildren(el("div", { className: "msg", textContent: greeting }));
    const questions = starters.split("|").map((s) => s.trim()).filter(Boolean);
    if (questions.length) add(el("div", { className: "starters" }, ...questions.map((q) => {
      const pill = el("button", { className: "pill", type: "button", textContent: q });
      pill.addEventListener("click", () => ask(q));
      return pill;
    })));
  }

  const setOpen = (open) => {
    panel.hidden = !open;
    launcher.ariaExpanded = String(open);
    launcher.ariaLabel = open ? "Close chat" : "Open chat";
    (open ? input : launcher).focus();
  };
  launcher.addEventListener("click", () => setOpen(panel.hidden));
  root.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) setOpen(false); });
  again.addEventListener("click", () => { start(); input.focus(); });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (busy) return;
    const question = input.value;
    input.value = "";
    ask(question);
  });

  start();
  const mount = () => document.body.append(host);
  if (document.body) mount(); else addEventListener("DOMContentLoaded", mount);
})();

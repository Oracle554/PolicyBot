/* Embed the PolicyBot store named by this script tag. */
(() => {
  const script = document.currentScript;
  const store = script.dataset.store;
  if (!/^\d+$/.test(store)) return;
  const url = new URL("../widget/" + store, script.src);
  function mount() {
    const host = document.createElement("div");
    document.body.append(host);
    const root = host.attachShadow({mode:"open"});
    root.innerHTML = `<style>
      :host{all:initial;position:fixed;right:max(16px,env(safe-area-inset-right));bottom:max(16px,env(safe-area-inset-bottom));z-index:2147483000;font:600 16px system-ui;color:#183b32}
      button{font:inherit;cursor:pointer;display:block;margin-left:auto;border:1px solid #59a68d;border-radius:40px;background:#123f34;color:white;padding:13px 20px;box-shadow:0 6px 22px #112c3033}
      button:focus-visible{outline:3px solid #efae44;outline-offset:3px}
      section{position:absolute;right:0;bottom:60px;width:min(400px,calc(100vw - 32px));height:min(580px,calc(100dvh - 95px));overflow:hidden;background:white;border-radius:20px;box-shadow:0 20px 70px #13292044;transform-origin:bottom right;opacity:0;transform:translateY(9px) scale(.98);visibility:hidden;transition:opacity .18s,transform .18s,visibility .18s}
      section.open{visibility:visible;opacity:1;transform:none}iframe{width:100%;height:100%;border:0}
      @media(prefers-reduced-motion:reduce){section{transition:none;transform:none}}
    </style><section id="panel" role="region" aria-label="Store policy chat" inert></section><button type="button" aria-expanded="false" aria-controls="panel">Ask PolicyBot</button>`;
    const panel = root.querySelector("section"), button = root.querySelector("button");
    let frame;
    function toggle(open) {
      panel.inert = !open;
      panel.classList.toggle("open",open);
      button.setAttribute("aria-expanded", String(open));
      button.textContent = open ? "Close chat" : "Ask PolicyBot";
      if (open && !frame) {
        frame = document.createElement("iframe");
        frame.title = "Store policy assistant";
        frame.src = url.href;
        frame.onload = () => { if (!panel.inert) frame.focus(); };
        panel.append(frame);
      } else if (open) frame.focus();
      else button.focus();
    }
    button.onclick = () => toggle(panel.inert);
    button.onkeydown = e => { if (e.key === "Escape") toggle(false); };
    window.addEventListener("message", e => {
      if (frame && e.origin === url.origin && e.source === frame.contentWindow && e.data === "policybot:close") toggle(false);
    });
  }
  if (document.body) mount(); else document.addEventListener("DOMContentLoaded",mount,{once:true});
})();

// Shows the panel described by the Python server and reports what happens in
// the page. All decisions are made by the server.
(() => {
  if (window.__speakablePanel) return;
  window.__speakablePanel = true;

  let root = null;
  let panel = null;
  let host = null;
  let nodes = new Map();
  let signing = false;
  let listening = false;
  let cameraOn = false;
  let photo = null;   // resolves the photo asked to camera.js
  let busy = false;
  let code = '';

  const toCamera = (data) => window.postMessage({ source: 'speakable-panel', ...data }, '*');
  const bytes = (base64) => Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  const base64 = (buffer) => btoa(Array.from(new Uint8Array(buffer), (b) => String.fromCharCode(b)).join(''));

  async function send(event) {
    const answer = await chrome.runtime.sendMessage({ type: 'event', event });
    if (!root) return;
    if (!answer?.ok) {
      signing = listening = false;
      panel.textContent = answer?.error || 'The SpeakAble server did not answer.';
      nodes = new Map();
      return;
    }
    show(answer.result);
  }

  function show({ view, style, overlay, hand, ...flags }) {
    ({ signing, listening } = flags);
    if (style) root.prepend(Object.assign(document.createElement('style'), { textContent: style }));
    if (overlay) toCamera({ type: 'overlay', png: bytes(overlay).buffer });
    const kept = new Map();
    for (const entry of view) {
      let node = nodes.get(entry.id);
      if (!node) {
        node = document.createElement(entry.tag);
        if (entry.tag === 'button') node.onclick = () => send({ type: 'click', id: entry.id });
      }
      if (entry.tag !== 'img') node.textContent = entry.text;
      node.className = entry.cls;
      node.disabled = Boolean(entry.disabled);
      kept.set(entry.id, node);
    }
    nodes = kept;
    // Elements are moved only when needed, so that clicks are not lost.
    const wanted = [...kept.values()];
    if (wanted.length !== panel.children.length || wanted.some((node, i) => panel.children[i] !== node)) {
      panel.replaceChildren(...wanted);
    }
    if (hand && kept.has('hand')) kept.get('hand').src = `data:image/png;base64,${hand}`;
  }

  window.addEventListener('message', ({ source, data }) => {
    if (source !== window || data?.source !== 'speakable-camera') return;
    if (data.type === 'camera') {
      cameraOn = data.on;
      if (root) send({ type: 'camera', on: cameraOn });
    } else if (data.type === 'snap') {
      photo?.(data.bytes);
    }
  });

  // While signing or listening, the server receives photos and captions.
  async function tick() {
    if (busy || !root) return;
    busy = true;
    if (signing) {
      const image = await new Promise((done) => {
        photo = done;
        toCamera({ type: 'snap' });
        setTimeout(done, 3000);
      });
      if (image) await send({ type: 'photo', image: base64(image) });
    }
    if (listening) await send({ type: 'captions', ...globalThis.SpeakAbleCaptions.read() });
    busy = false;
  }

  function mount() {
    host = document.createElement('div');
    root = host.attachShadow({ mode: 'closed' });
    panel = Object.assign(document.createElement('section'), { className: 'panel' });
    root.append(panel);
    document.documentElement.append(host);
    send({ type: 'start' }).then(() => toCamera({ type: 'hello' }));
  }

  chrome.runtime.onMessage.addListener((data) => {
    if (root && data.type === 'toggle-listening') send({ type: 'click', id: 'listen' });
  });

  // Meet changes page without reloading: the address is checked regularly.
  setInterval(() => {
    const now = location.pathname.match(/^\/[a-z]{3}-[a-z]{4}-[a-z]{3}$/i)?.[0] || '';
    if (now === code) return;
    host?.remove();
    root = null;
    nodes = new Map();
    signing = listening = false;
    code = now;
    if (code) mount();
  }, 1000);
  setInterval(tick, 300);
})();

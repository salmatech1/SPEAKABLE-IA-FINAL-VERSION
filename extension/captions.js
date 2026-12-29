// Reads the live captions of Google Meet (the "CC" button): the participants'
// speech as text, made by Google, with nothing to install.
// Meet has no public API for its captions, so this reads the page: the
// captions area is the region labelled "Captions" (or its translation); each
// caption item has the speaker's picture, the name and then the text.
(() => {
  const REGION_LABEL = /aption|sous-titre|subt[ií]tulo|untertitel|sottotitol|legenda|ondertitel|字幕|자막|ترجمة|الترجمة/i;
  const BUTTON_LABEL = /aption|sous-titre|subt[ií]tulo|untertitel|sottotitol|legenda|ondertitel/i;

  function findRegion() {
    for (const element of document.querySelectorAll('[role="region"][aria-label]')) {
      if (REGION_LABEL.test(element.getAttribute('aria-label'))) return element;
    }
    return null;
  }

  // Meet's own button: "Turn on captions" / "Activer les sous-titres" (not the
  // captions settings button).
  const SWITCH_LABEL = /(turn (on|off)|show|hide|activer|d[ée]sactiver|afficher|masquer|activar|desactivar|einschalten|ausschalten|attiva|disattiva|ativar|desativar)/i;
  function findButton() {
    const buttons = [...document.querySelectorAll('button[aria-label]')]
      .filter((button) => BUTTON_LABEL.test(button.getAttribute('aria-label')));
    return buttons.find((button) => SWITCH_LABEL.test(button.getAttribute('aria-label')))
      || buttons.find((button) => button.hasAttribute('aria-pressed'))
      || null;
  }

  const OFF_LABEL = /(turn off|hide|d[ée]sactiver|masquer|desactivar|ausschalten|disattiva|desativar)/i;

  // Captions on: the region is there, or Meet's button offers to turn them off.
  function captionsShown() {
    if (findRegion()) return true;
    const button = findButton();
    if (!button) return false;
    if (button.getAttribute('aria-pressed') === 'true') return true;
    return OFF_LABEL.test(button.getAttribute('aria-label'));
  }

  function turnOn() {
    if (captionsShown()) return true; // never click when they are on

    const button = findButton();
    if (!button) return false;
    button.click();
    return true;
  }

  // Elements holding text directly (the speaker name, pieces of the caption).
  const leaves = (node) => [...node.querySelectorAll('*')]
    .filter((el) => !el.firstElementChild && el.tagName !== 'IMG' && el.textContent.trim());

  // One caption item -> {speaker, text}: the name comes first, then the text.
  function readItem(item) {
    const parts = leaves(item);
    const speaker = parts.length > 1 ? parts[0].textContent.trim() : '';
    let text = item.textContent.replace(/\s+/g, ' ').trim();
    if (speaker && text.startsWith(speaker)) text = text.slice(speaker.length);
    return { speaker, text: text.trim() };
  }

  function items(region) {
    // An item: the smallest block around a speaker picture that holds both
    // the name and the text. Without pictures: the children of the region's list.
    const found = new Set();
    for (const img of region.querySelectorAll('img')) {
      let node = img.parentElement;
      while (node && node !== region && leaves(node).length < 2) node = node.parentElement;
      if (node && node !== region) found.add(node);
    }
    if (found.size) return [...found];
    const list = region.firstElementChild || region;
    return [...list.children];
  }

  // What the captions area shows now; the server finds the new sentences.
  const ids = new WeakMap();
  let count = 0;
  let lastClick = 0;

  function read() {
    const region = findRegion();
    if (!region) {
      if (captionsShown()) return { state: 'waiting', items: [] };
      if (!findButton()) return { state: 'no-button', items: [] };
      if (Date.now() - lastClick > 8000) { lastClick = Date.now(); turnOn(); }
      return { state: 'off', items: [] };
    }
    return {
      state: 'on',
      items: items(region).map((item) => {
        if (!ids.has(item)) ids.set(item, count++);
        return { id: ids.get(item), ...readItem(item) };
      }),
    };
  }

  globalThis.SpeakAbleCaptions = { read };
})();

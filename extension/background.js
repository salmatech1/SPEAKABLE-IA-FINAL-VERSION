// A page of meet.google.com cannot call the local server: this relays.
chrome.runtime.onMessage.addListener((data, sender, reply) => {
  if (data.type !== 'event') return;
  fetch('http://127.0.0.1:8770/event', { method: 'POST', body: JSON.stringify(data.event) })
    .then(async (response) => {
      if (!response.ok) throw new Error(`Server error ${response.status}.`);
      reply({ ok: true, result: await response.json() });
    })
    .catch((error) => reply({ ok: false, error: `${error.message} Start lancer-serveur.bat, then reload this page.` }));
  return true;
});

chrome.action.onClicked.addListener((tab) => {
  chrome.tabs.sendMessage(tab.id, { type: 'toggle-listening' }).catch(() => {});
});

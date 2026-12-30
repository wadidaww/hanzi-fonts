// Firefox loads the catalog first via background.scripts. Chromium uses a worker.
if (typeof importScripts === "function") {
  importScripts("shared/fonts-catalog.js");
}

const api = globalThis.browser ?? globalThis.chrome;

api.runtime.onInstalled.addListener(async () => {
  const existing = await api.storage.local.get(["global", "siteOverrides", "uploadedFonts"]);
  const init = {};
  if (!existing.global) init.global = HFRCatalog.DEFAULT_STORAGE.global;
  if (!existing.siteOverrides) init.siteOverrides = {};
  if (!existing.uploadedFonts) init.uploadedFonts = [];
  if (Object.keys(init).length > 0) {
    await api.storage.local.set(init);
  }
  await updateBadgeForActiveTab();
});

async function updateBadgeForTab(tabId, url) {
  if (!tabId) return;
  try {
    const storage = await api.storage.local.get(["global", "siteOverrides"]);
    let hostname = "";
    try {
      if (url && /^https?:/.test(url)) {
        hostname = new URL(url).hostname;
      }
    } catch (_) {}

    const cfg = HFRCatalog.getEffectiveConfig(storage, hostname);
    if (cfg.enabled) {
      await api.action.setBadgeText({ tabId, text: "ON" });
      await api.action.setBadgeBackgroundColor({ tabId, color: "#2563EB" });
    } else {
      await api.action.setBadgeText({ tabId, text: "" });
    }
  } catch (_) {}
}

async function updateBadgeForActiveTab() {
  try {
    const [tab] = await api.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.id) {
      await updateBadgeForTab(tab.id, tab.url);
    }
  } catch (_) {}
}

api.tabs.onActivated.addListener(async ({ tabId }) => {
  try {
    const tab = await api.tabs.get(tabId);
    await updateBadgeForTab(tabId, tab.url);
  } catch (_) {}
});

api.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status === "loading" || changeInfo.url) {
    updateBadgeForTab(tabId, tab.url);
  }
});

api.storage.onChanged.addListener(() => {
  updateBadgeForActiveTab();
});

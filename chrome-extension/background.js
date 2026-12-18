importScripts("shared/fonts-catalog.js");

chrome.runtime.onInstalled.addListener(async () => {
  const existing = await chrome.storage.local.get(["global", "siteOverrides", "uploadedFonts"]);
  const init = {};
  if (!existing.global) init.global = HFRCatalog.DEFAULT_STORAGE.global;
  if (!existing.siteOverrides) init.siteOverrides = {};
  if (!existing.uploadedFonts) init.uploadedFonts = [];
  if (Object.keys(init).length > 0) {
    await chrome.storage.local.set(init);
  }
  await updateBadgeForActiveTab();
});

async function updateBadgeForTab(tabId, url) {
  if (!tabId) return;
  try {
    const storage = await chrome.storage.local.get(["global", "siteOverrides"]);
    let hostname = "";
    try {
      if (url && /^https?:/.test(url)) {
        hostname = new URL(url).hostname;
      }
    } catch (_) {}

    const cfg = HFRCatalog.getEffectiveConfig(storage, hostname);
    if (cfg.enabled) {
      await chrome.action.setBadgeText({ tabId, text: "ON" });
      await chrome.action.setBadgeBackgroundColor({ tabId, color: "#2563EB" });
    } else {
      await chrome.action.setBadgeText({ tabId, text: "" });
    }
  } catch (_) {}
}

async function updateBadgeForActiveTab() {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.id) {
      await updateBadgeForTab(tab.id, tab.url);
    }
  } catch (_) {}
}

chrome.tabs.onActivated.addListener(async ({ tabId }) => {
  try {
    const tab = await chrome.tabs.get(tabId);
    await updateBadgeForTab(tabId, tab.url);
  } catch (_) {}
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status === "loading" || changeInfo.url) {
    updateBadgeForTab(tabId, tab.url);
  }
});

chrome.storage.onChanged.addListener(() => {
  updateBadgeForActiveTab();
});

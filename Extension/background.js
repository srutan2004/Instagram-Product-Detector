// background.js — safe content script injection
chrome.action.onClicked.addListener(async (tab) => {
  try {
    const url = tab.url || "";
    if (url.startsWith("chrome://") || url.startsWith("chrome-extension://")) {
      console.warn(
        "Sidebar cannot be toggled on chrome:// or extension pages."
      );
      return;
    }

    // Try sending message to content script
    await chrome.tabs.sendMessage(tab.id, { action: "toggle-sidebar" });
  } catch (e) {
    // If content script not injected, inject it
    try {
      await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        files: ["content_script.js"],
      });
      chrome.tabs.sendMessage(tab.id, { action: "toggle-sidebar" });
    } catch (err) {
      console.error("Could not toggle sidebar:", err);
    }
  }
});

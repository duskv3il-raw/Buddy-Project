chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'extension-ready') {
    chrome.tabs.query({ audible: true }, (tabs) => {
      const activeTab = tabs[0];
      if (activeTab) {
        console.log('Audible tab detected:', activeTab.title || activeTab.url);
      }
    });
  }
});

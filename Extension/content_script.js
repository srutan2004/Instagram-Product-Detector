(() => {
  if (window.__insta_reel_sidebar_injected) return;
  window.__insta_reel_sidebar_injected = true;

  let lastReelId = null;
  let currentIframe = null;

  // Listen for messages from extension icon or sidebar
  chrome.runtime.onMessage.addListener((msg) => {
    if (msg?.action === "toggle-sidebar") {
      toggleSidebar();
    }
  });

  window.addEventListener("message", (event) => {
    if (!event.data) return;
    if (event.data.type === "close-sidebar" || event.data.type === "hide-sidebar") {
      if (currentIframe) {
        currentIframe.remove();
        currentIframe = null;
      }
    } else if (event.data.type === "request-page-url") {
      currentIframe?.contentWindow?.postMessage(
        { type: "init", url: location.href },
        "*"
      );
    }
  });

  // Observe both URL and DOM to detect reels (modals or page)
  function observeReelChanges() {
    let lastUrl = location.href;

    const checkChanges = () => {
      const currentUrl = location.href;

      if (currentUrl !== lastUrl) {
        lastUrl = currentUrl;
        handleReelDetection(currentUrl);
      } else {
        // Check for dynamic modal content (reels in feed/explore)
        const reelId = extractReelId(currentUrl);
        if (reelId && reelId !== lastReelId) {
          lastReelId = reelId;
          injectOrUpdateSidebar(currentUrl);
        }
      }
    };

    setInterval(checkChanges, 1000);
  }

  // Inject or update sidebar with new URL
  function injectOrUpdateSidebar(currentUrl) {
    if (!currentIframe) {
      injectSidebar(currentUrl);
    } else {
      currentIframe.contentWindow?.postMessage(
        { type: "init", url: currentUrl },
        "*"
      );
    }
  }

  function handleReelDetection(url) {
    if (isReelUrl(url)) {
      const reelId = extractReelId(url);
      if (reelId && reelId !== lastReelId) {
        lastReelId = reelId;
        injectOrUpdateSidebar(url);
      }
    } else {
      if (currentIframe) {
        currentIframe.remove();
        currentIframe = null;
        lastReelId = null;
      }
    }
  }

  // Show the sidebar
  function injectSidebar(currentUrl) {
    if (currentIframe) return;

    const iframe = document.createElement("iframe");
    iframe.id = "insta-reel-sidebar-iframe";
    iframe.src = chrome.runtime.getURL("sidebar.html");

    Object.assign(iframe.style, {
      position: "fixed",
      top: "25vh",
      right: "-400px",
      width: "18vw",
      height: "50vh",
      border: "none",
      borderRadius: "12px",
      zIndex: 999999,
      boxShadow: "0 4px 20px rgba(0,0,0,0.5)",
      background: "#121212",
      transition: "right 0.4s ease",
    });

    document.body.appendChild(iframe);
    currentIframe = iframe;

    // Animate in
    setTimeout(() => {
      iframe.style.right = "2vw";
    }, 50);

    makeDraggableResizable(iframe);

    iframe.addEventListener("load", () => {
      iframe.contentWindow?.postMessage({ type: "init", url: currentUrl }, "*");
    });
  }

  function toggleSidebar() {
    if (currentIframe) {
      currentIframe.remove();
      currentIframe = null;
    } else {
      injectSidebar(location.href);
    }
  }

  function isReelUrl(url) {
    return /\/reels?\/[a-zA-Z0-9_-]+/.test(url);
  }

  function extractReelId(url) {
    const match = url.match(/\/reels?\/([^\/?#]+)/);
    return match ? match[1] : null;
  }

  function makeDraggableResizable(el) {
    el.style.resize = "both";
    el.style.overflow = "auto";
    el.style.cursor = "move";

    let offsetX = 0;
    let offsetY = 0;
    let isDragging = false;

    el.addEventListener("mousedown", (e) => {
      if (e.target !== el) return;
      isDragging = true;
      offsetX = e.clientX - el.offsetLeft;
      offsetY = e.clientY - el.offsetTop;
      e.preventDefault();
    });

    window.addEventListener("mousemove", (e) => {
      if (!isDragging) return;
      el.style.left = e.clientX - offsetX + "px";
      el.style.top = e.clientY - offsetY + "px";
      el.style.right = "auto";
    });

    window.addEventListener("mouseup", () => {
      isDragging = false;
    });
  }

  // Start observer
  observeReelChanges();
})();

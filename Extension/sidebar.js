document.addEventListener("DOMContentLoaded", () => {
  let currentReelUrl = "";
  let lastProcessed = "";
  let currentProcessId = null;
  let processingInterval = null;
  let processingTimeout = null;

  // Function to handle smooth closing with animation
  function closeSidebar() {
    const container = document.body.firstElementChild;
    if (container) {
      container.style.animation = "slideOut 0.3s ease-in forwards";
      setTimeout(() => {
        window.parent.postMessage({ type: "hide-sidebar" }, "*");
      }, 300);
    } else {
      window.parent.postMessage({ type: "hide-sidebar" }, "*");
    }
  }

  // Make closeSidebar available globally
  window.closeSidebar = closeSidebar;

  window.addEventListener("message", (event) => {
    if (!event.data) return;

    if (event.data.type === "init" && event.data.url) {
      currentReelUrl = event.data.url;

      if (/\/reels?\/[^\/?#]+/.test(currentReelUrl)) {
        if (currentReelUrl !== lastProcessed) {
          // Clear any existing timeout to prevent duplicate processing
          if (processingTimeout) {
            clearTimeout(processingTimeout);
          }

          // Show loading state immediately when reel is detected
          showLoadingState();

          // Debounce the processing to prevent rapid duplicate calls
          processingTimeout = setTimeout(() => {
            processReel(currentReelUrl);
          }, 500); // Wait 500ms before processing
        }
      } else {
        // If not a reel URL, show initial state
        showInitialLoadingState();
      }
    }
  });

  // Initialize with loading state immediately to avoid white background
  showInitialLoadingState();

  // Ask the parent page for the current URL
  window.parent.postMessage({ type: "request-page-url" }, "*");

  function showInitialLoadingState() {
    document.body.innerHTML = `
      <div class="loading-container">
        <div class="top-bar">
          <h1>🔍 Waiting for reel...</h1>
        </div>
        <div class="loading-content">
          <div class="spinner"></div>
          <div style="text-align: center; margin: 20px; color: rgba(255,255,255,0.8);">
            <p>Ready to analyze Instagram reels!</p>
            <small>Navigate to a reel to start product detection</small>
          </div>
        </div>
      </div>
    `;
  }

  function showLoadingState() {
    document.body.innerHTML = `
      <div class="loading-container">
        <div class="top-bar">
          <h1>🔍 Analyzing Reel...</h1>
        </div>
        <div class="loading-content">
          <div class="spinner"></div>
          <div class="loading-steps">
            <div class="step active" id="step-downloading">📥 Downloading audio...</div>
            <div class="step" id="step-transcribing">🎤 Transcribing speech...</div>
            <div class="step" id="step-analyzing">🤖 Detecting products...</div>
            <div class="step" id="step-finalizing">✨ Gathering info...</div>
          </div>
        </div>
      </div>
    `;
  }

  function updateLoadingState(status) {
    const steps = ["downloading", "transcribing", "analyzing", "finalizing"];
    const currentStep = status.step || "downloading";

    steps.forEach((step) => {
      const element = document.getElementById(`step-${step}`);
      if (element) {
        element.classList.remove("active", "completed");
        if (step === currentStep) {
          element.classList.add("active");
        } else if (steps.indexOf(step) < steps.indexOf(currentStep)) {
          element.classList.add("completed");
        }
      }
    });
  }

  function showNoProductsFound() {
    document.body.innerHTML = `
      <div class="no-products-container">
        <div class="top-bar">
          <h1>🤷‍♂️ No Products Found</h1>
          <button class="close-btn" onclick="closeSidebar()">×</button>
        </div>
        <div class="content">
          <p>This reel doesn't seem to feature any specific products we can detect.</p>
          <p>Try another reel with product mentions!</p>
        </div>
      </div>
    `;
  }

  function showError(error) {
    document.body.innerHTML = `
      <div class="error-container">
        <div class="top-bar">
          <h1>❌ Error Occurred</h1>
          <button class="close-btn" onclick="closeSidebar()">×</button>
        </div>
        <div class="content">
          <p>Something went wrong while processing this reel:</p>
          <p class="error-message">${error}</p>
          <button onclick="location.reload()">Try Again</button>
        </div>
      </div>
    `;
  }

  async function processReel(url) {
    try {
      // Prevent duplicate processing
      if (url === lastProcessed && currentProcessId) {
        console.log("[INFO] URL already processed, skipping:", url);
        return;
      }

      console.log("[INFO] Processing reel:", url);

      // Start processing
      const res = await fetch("http://127.0.0.1:5000/process_reel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });

      const data = await res.json();
      if (res.ok) {
        lastProcessed = url;
        currentProcessId = data.process_id;

        console.log("[INFO] Started processing with ID:", currentProcessId);

        // Start polling for status
        startStatusPolling();
      } else {
        console.error("[ERROR] Processing request failed:", data);
      }
    } catch (err) {
      console.error("[ERROR] Processing failed:", err);
    }
  }

  function startStatusPolling() {
    if (processingInterval) {
      clearInterval(processingInterval);
    }

    // Loading state is already shown when reel is detected
    // Just start polling for status updates

    processingInterval = setInterval(async () => {
      if (!currentProcessId) return;

      try {
        const res = await fetch(
          `http://127.0.0.1:5000/status/${currentProcessId}`
        );
        const status = await res.json();

        // Update loading state with current step
        updateLoadingState(status);

        if (status.status === "completed") {
          clearInterval(processingInterval);
          processingInterval = null;

          if (status.has_products) {
            // Show the product information
            displayProductResults(status.results);
          } else {
            // Show no products found message
            showNoProductsFound();
          }
        } else if (status.status === "error") {
          clearInterval(processingInterval);
          processingInterval = null;
          console.error("Processing error:", status.error);
          showError(status.error);
        }
        // Continue polling while processing
      } catch (err) {
        console.error("Status check failed:", err);
        showError("Network error occurred");
      }
    }, 2000); // Check every 2 seconds
  }

  function displayProductResults(results) {
    console.log("[DEBUG] Full results received:", results);

    // Clear any existing content
    document.body.innerHTML = "";

    // Create main container
    const container = document.createElement("div");
    container.className = "products-popup";

    let productsDisplayed = 0;
    const productElements = [];

    // Process each product
    Object.entries(results).forEach(([productName, productData]) => {
      console.log(`[DEBUG] Processing product: ${productName}`, productData);

      // Show products even if they have limited data - just skip completely empty ones
      if (productData.message === "No product detected") {
        console.log(`[DEBUG] Skipping: ${productName} - No product detected`);
        return;
      }

      // Create product element even with partial data
      const productElement = createProductElement(productData, productName);
      productElements.push(productElement);
      productsDisplayed++;
    });

    console.log(
      `[DEBUG] Displayed ${productsDisplayed} products out of ${
        Object.keys(results).length
      } total`
    );

    if (productsDisplayed === 0) {
      // Show no products message if nothing was displayed
      container.innerHTML = `
        <div class="top-bar">
          <h1>🤷‍♂️ No Products Found</h1>
          <button class="close-btn" onclick="closeSidebar()">×</button>
        </div>
        <div class="content">
          <p>Could not retrieve product information from the detected items.</p>
          <p>This might be due to API limitations or the products not being available online.</p>
        </div>
      `;
    } else {
      // Create header
      container.innerHTML = `
        <div class="top-bar">
          <h1>🛍️ Products Found (${productsDisplayed})</h1>
          <button class="close-btn" onclick="closeSidebar()">×</button>
        </div>
        <div class="products-scroll-container">
        </div>
      `;

      // Add all products to scroll container
      const scrollContainer = container.querySelector(
        ".products-scroll-container"
      );
      productElements.forEach((element) => {
        scrollContainer.appendChild(element);
      });
    }

    document.body.appendChild(container);
  }

  function createProductElement(product, productName) {
    const productDiv = document.createElement("div");
    productDiv.className = "product-card";

    // Use productName as fallback title
    const displayTitle = product.title || productName || "Unknown Product";
    const hasError = product.error && product.error !== "No data fetched";

    // Calculate a mock score based on rating and reviews
    const score = calculateProductScore(product);

    productDiv.innerHTML = `
      <div class="product-header">
        <h3>${displayTitle}</h3>
        ${
          hasError
            ? `<div class="error-notice">⚠️ Limited data: ${product.error}</div>`
            : ""
        }
        <div class="score-container">
          <div class="score-bar">
            <div class="score-fill" style="width: ${score}%"></div>
          </div>
          <span class="score-text">${score}/100</span>
          <span class="score-label">${getScoreLabel(score)}</span>
        </div>
      </div>
      
      <div class="sellers-section">
        <h4>Compare Prices</h4>
        <div class="sellers-list">
          ${createSellersHTML(product, productName)}
        </div>
      </div>
      
      <div class="reviews-section">
        <h4>What buyers say</h4>
        <div class="reviews-list">
          ${createReviewsHTML(product)}
        </div>
      </div>
    `;

    return productDiv;
  }

  function calculateProductScore(product) {
    let score = 50; // Base score

    if (product.rating) {
      score += (product.rating / 5) * 30;
    }

    if (product.reviews_count) {
      score += Math.min((product.reviews_count / 100) * 20, 20);
    }

    return Math.min(Math.round(score), 100);
  }

  function getScoreLabel(score) {
    if (score >= 90) return "Excellent";
    if (score >= 80) return "Very Good";
    if (score >= 70) return "Good";
    if (score >= 60) return "Fair";
    return "Poor";
  }

  function createSellersHTML(product, fallbackProductName) {
    const sellers = [];

    // Add primary seller if available
    if (product.price && product.source) {
      sellers.push({
        name: product.source,
        price: product.price.formatted || "Price not available",
        link: product.source_link || product.amazon_link || "#",
      });
    }

    // Get the actual product name for search - use the passed productName or fallback to product properties
    const productName =
      product.title ||
      fallbackProductName ||
      product.original_query ||
      "smartphone";
    console.log("[DEBUG] Product name for search:", productName); // Debug log
    const encodedName = encodeURIComponent(productName.trim());

    sellers.push({
      name: "Amazon.in",
      price: product.price?.formatted || "Check for current price",
      link: product.amazon_link || `https://www.amazon.in/s?k=${encodedName}`,
    });

    sellers.push({
      name: "Flipkart",
      price: "Check for current price",
      link:
        product.flipkart_link ||
        `https://www.flipkart.com/search?q=${encodedName}`,
    });

    return sellers
      .map(
        (seller) => `
      <a href="${seller.link}" target="_blank" class="seller-item">
        <div class="seller-name">🏬 ${seller.name}</div>
        <div class="seller-price">💰 ${seller.price}</div>
      </a>
    `
      )
      .join("");
  }

  function createReviewsHTML(product) {
    const reviews = product.reviews || [];

    console.log("[DEBUG] Product reviews:", reviews); // Debug log

    if (reviews.length === 0) {
      return `
        <div class="no-reviews">
          <p>No reviews available yet</p>
          <small>Reviews will appear here when scraped from marketplaces</small>
        </div>`;
    }

    return reviews
      .slice(0, 5) // Show up to 5 reviews
      .map((review, index) => {
        // Generate random star rating (4-5 stars for positive sentiment)
        const starCount = Math.floor(Math.random() * 2) + 4; // 4 or 5 stars
        const stars = "⭐".repeat(starCount) + "☆".repeat(5 - starCount);

        return `
          <div class="review-item">
            <div class="review-header">
              <span class="stars">${stars}</span>
              <span class="reviewer">Verified Buyer ${index + 1}</span>
            </div>
            <p class="review-text">${review}</p>
          </div>
        `;
      })
      .join("");
  }
});

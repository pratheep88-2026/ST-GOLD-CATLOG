const PAGE_SIZE = 24;
const state = {
  products: [],
  category: "All designs",
  query: "",
  sort: "featured",
  visible: PAGE_SIZE,
};

const grid = document.querySelector("#product-grid");
const filters = document.querySelector("#category-filters");
const search = document.querySelector("#catalogue-search");
const sort = document.querySelector("#catalogue-sort");
const count = document.querySelector("#catalogue-count");
const emptyState = document.querySelector("#empty-state");
const loadMore = document.querySelector("#load-more");
const dialog = document.querySelector("#product-dialog");
const dialogImage = document.querySelector("#dialog-image");
const dialogCategory = document.querySelector("#dialog-category");
const dialogTitle = document.querySelector("#dialog-title");
const dialogReference = document.querySelector("#dialog-reference");
const dialogInquiry = document.querySelector("#dialog-inquiry");

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

function getFilteredProducts() {
  const query = state.query.trim().toLocaleLowerCase();
  const products = state.products.filter((product) => {
    const matchesCategory = state.category === "All designs" || product.category === state.category;
    const matchesQuery = !query || `${product.title} ${product.category} ${product.reference}`.toLocaleLowerCase().includes(query);
    return matchesCategory && matchesQuery;
  });

  if (state.sort === "name") {
    products.sort((a, b) => a.title.localeCompare(b.title));
  } else if (state.sort === "category") {
    products.sort((a, b) => a.category.localeCompare(b.category) || a.title.localeCompare(b.title));
  }
  return products;
}

function renderFilters() {
  const counts = new Map();
  for (const product of state.products) {
    counts.set(product.category, (counts.get(product.category) || 0) + 1);
  }

  const categories = ["All designs", ...Array.from(counts.keys()).sort((a, b) => a.localeCompare(b))];
  filters.innerHTML = categories.map((category) => {
    const active = state.category === category;
    const total = category === "All designs" ? state.products.length : counts.get(category);
    return `<button class="category-chip${active ? " active" : ""}" type="button" data-category="${escapeHtml(category)}" aria-pressed="${active}">${escapeHtml(category)}<span>${total}</span></button>`;
  }).join("");
}

function productCard(product, index) {
  return `<article class="product-card" style="animation-delay:${Math.min(index % PAGE_SIZE, 12) * 25}ms">
    <button class="product-image-button" type="button" data-product-id="${escapeHtml(product.id)}" aria-label="View ${escapeHtml(product.title)}">
      <img src="${escapeHtml(product.image)}" alt="${escapeHtml(product.title)}" loading="${index < 8 ? "eager" : "lazy"}" decoding="async">
      <span class="image-view-label">View design ↗</span>
    </button>
    <div class="product-meta">
      <div><p class="product-category">${escapeHtml(product.category)}</p><h3 class="product-title">${escapeHtml(product.title)}</h3></div>
      <span class="product-ref">${escapeHtml(product.reference)}</span>
    </div>
  </article>`;
}

function renderProducts() {
  const products = getFilteredProducts();
  const shown = products.slice(0, state.visible);
  grid.innerHTML = shown.map(productCard).join("");
  const hasResults = products.length > 0;
  emptyState.hidden = hasResults;
  grid.hidden = !hasResults;
  count.textContent = `${products.length} ${products.length === 1 ? "design" : "designs"}${state.category === "All designs" ? " in our collection" : ` in ${state.category}`}`;
  loadMore.hidden = products.length <= shown.length;
  renderFilters();
}

function openProduct(product) {
  dialogImage.src = product.image;
  dialogImage.alt = product.title;
  dialogCategory.textContent = product.category;
  dialogTitle.textContent = product.title;
  dialogReference.textContent = `Design reference · ${product.reference}`;
  const message = `Hello ST Gold Covering, I would like to enquire about ${product.title} (${product.category}, reference ${product.reference}).`;
  dialogInquiry.href = `https://wa.me/?text=${encodeURIComponent(message)}`;
  dialog.showModal();
}

filters.addEventListener("click", (event) => {
  const button = event.target.closest("[data-category]");
  if (!button) return;
  state.category = button.dataset.category;
  state.visible = PAGE_SIZE;
  renderProducts();
});

search.addEventListener("input", () => {
  state.query = search.value;
  state.visible = PAGE_SIZE;
  renderProducts();
});

sort.addEventListener("change", () => {
  state.sort = sort.value;
  state.visible = PAGE_SIZE;
  renderProducts();
});

grid.addEventListener("click", (event) => {
  const button = event.target.closest("[data-product-id]");
  if (!button) return;
  const product = state.products.find((item) => item.id === button.dataset.productId);
  if (product) openProduct(product);
});

loadMore.addEventListener("click", () => {
  state.visible += PAGE_SIZE;
  renderProducts();
});

document.querySelector("#clear-filters").addEventListener("click", () => {
  state.category = "All designs";
  state.query = "";
  search.value = "";
  state.visible = PAGE_SIZE;
  renderProducts();
});

document.querySelector("#dialog-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});
dialog.addEventListener("close", () => {
  dialogImage.removeAttribute("src");
});
document.addEventListener("keydown", (event) => {
  if (event.key === "/" && !dialog.open && !["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) {
    event.preventDefault();
    search.focus();
  }
  if (event.key === "Escape" && dialog.open) dialog.close();
});

fetch("./catalog.json")
  .then((response) => {
    if (!response.ok) throw new Error(`Catalogue request failed (${response.status})`);
    return response.json();
  })
  .then((catalogue) => {
    if (!Array.isArray(catalogue.products) || catalogue.products.length === 0) {
      throw new Error("The catalogue contains no products. Run the catalogue generator and reload.");
    }
    state.products = catalogue.products;
    renderProducts();
  })
  .catch((error) => {
    count.textContent = "The catalogue could not be loaded.";
    grid.innerHTML = `<p class="catalogue-error">${escapeHtml(error.message)}</p>`;
    console.error("Unable to load the ST Gold Covering catalogue:", error);
  });

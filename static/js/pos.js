/**
 * ElectroPro - POS Billing & Dynamic Measurement Engine
 * Handles live product search, dynamic cut-to-length pricing (metres/feet),
 * GST computation, discounts, customer wholesale rate switching,
 * responsive Grid/List views, and mobile cart drawer.
 */

(function () {
    'use strict';

    // State
    let cart = []; // Array of { product, quantity, unit_price, discount_amount }
    let products = [];
    let isWholesaleMode = false;
    let currentViewMode = 'grid'; // 'grid' or 'list'
    let activeCategoryId = '';

    document.addEventListener('DOMContentLoaded', function () {
        const rawJsonEl = document.getElementById('productsDataJson');
        if (rawJsonEl) {
            try {
                products = JSON.parse(rawJsonEl.textContent);
            } catch (e) {
                console.error("Failed to parse products json", e);
            }
        }

        initProductCatalog();
        initCategoryPills();
        initViewModeSwitcher();
        initCustomerSelect();
        initCartEvents();
        initDiscountAndPaymentEvents();
        initPreselectedCustomer();
    });

    /**
     * Preselect customer if loaded via URL parameter
     */
    function initPreselectedCustomer() {
        const customerSelect = document.getElementById('customerSelect');
        const preselectedId = customerSelect ? customerSelect.getAttribute('data-preselected') : '';
        if (customerSelect && preselectedId) {
            customerSelect.value = preselectedId;
            triggerCustomerChange(customerSelect);
        }
    }

    /**
     * Category Pills Navigation
     */
    function initCategoryPills() {
        const pillContainer = document.getElementById('categoryPillList');
        const categoryFilter = document.getElementById('posCategoryFilter');
        const searchInput = document.getElementById('posProductSearch');

        if (!pillContainer) return;

        pillContainer.querySelectorAll('.pos-cat-pill').forEach(pill => {
            pill.addEventListener('click', function () {
                pillContainer.querySelectorAll('.pos-cat-pill').forEach(p => p.classList.remove('active'));
                this.classList.add('active');

                activeCategoryId = this.getAttribute('data-category-id') || '';
                if (categoryFilter) categoryFilter.value = activeCategoryId;

                if (window.reRenderCatalog) {
                    window.reRenderCatalog(searchInput ? searchInput.value : '', activeCategoryId);
                }
            });
        });
    }

    /**
     * View Mode Switcher (Grid View vs List View)
     */
    function initViewModeSwitcher() {
        const gridBtn = document.getElementById('viewModeGridBtn');
        const listBtn = document.getElementById('viewModeListBtn');
        const gridContainer = document.getElementById('posProductGrid');
        const listContainer = document.getElementById('posProductListView');
        const searchInput = document.getElementById('posProductSearch');

        if (gridBtn && listBtn) {
            gridBtn.addEventListener('click', function () {
                currentViewMode = 'grid';
                gridBtn.classList.add('active');
                listBtn.classList.remove('active');
                if (gridContainer) gridContainer.classList.remove('d-none');
                if (listContainer) listContainer.classList.add('d-none');
                if (window.reRenderCatalog) {
                    window.reRenderCatalog(searchInput ? searchInput.value : '', activeCategoryId);
                }
            });

            listBtn.addEventListener('click', function () {
                currentViewMode = 'list';
                listBtn.classList.add('active');
                gridBtn.classList.remove('active');
                if (gridContainer) gridContainer.classList.add('d-none');
                if (listContainer) listContainer.classList.remove('d-none');
                if (window.reRenderCatalog) {
                    window.reRenderCatalog(searchInput ? searchInput.value : '', activeCategoryId);
                }
            });
        }
    }

    /**
     * Product Search and Live Catalog Rendering
     */
    function initProductCatalog() {
        const searchInput = document.getElementById('posProductSearch');
        const clearSearchBtn = document.getElementById('clearSearchBtn');
        const categoryFilter = document.getElementById('posCategoryFilter');
        const gridContainer = document.getElementById('posProductGrid');
        const listContainer = document.getElementById('posProductListView');

        function renderCatalog(filterText = '', categoryId = '') {
            const lowerFilter = filterText.toLowerCase().trim();

            const filtered = products.filter(p => {
                const matchesSearch = !lowerFilter ||
                    p.name.toLowerCase().includes(lowerFilter) ||
                    p.code.toLowerCase().includes(lowerFilter) ||
                    (p.sku && p.sku.toLowerCase().includes(lowerFilter));

                const matchesCat = !categoryId || p.category_id.toString() === categoryId.toString();

                return matchesSearch && matchesCat;
            });

            // Update mobile count indicator
            const mobileProductCount = document.getElementById('mobileProductCount');
            if (mobileProductCount) mobileProductCount.textContent = filtered.length;

            if (currentViewMode === 'grid') {
                renderGridView(filtered, filterText);
            } else {
                renderListView(filtered, filterText);
            }
        }

        function renderGridView(items, filterText) {
            if (!gridContainer) return;
            gridContainer.innerHTML = '';

            if (items.length === 0) {
                gridContainer.innerHTML = `
                    <div class="col-12 text-center py-5 text-muted">
                        <i class="bi bi-search fs-2 d-block mb-2 text-muted opacity-50"></i>
                        <p class="mb-0 fw-semibold">No products found matching "${filterText}"</p>
                        <small class="text-muted">Try clearing the search or switching categories.</small>
                    </div>
                `;
                return;
            }

            items.forEach(p => {
                const price = isWholesaleMode ? p.wholesale_price : p.retail_price;
                const isOut = p.stock <= 0;
                const isLow = p.stock > 0 && p.stock <= 10;
                
                let stockClass = 'in-stock';
                let stockIcon = 'bi-check-circle-fill';
                let stockText = `${p.stock} ${p.unit}`;

                if (isOut) {
                    stockClass = 'out-of-stock';
                    stockIcon = 'bi-x-circle-fill';
                    stockText = 'Out of Stock';
                } else if (isLow) {
                    stockClass = 'low-stock';
                    stockIcon = 'bi-exclamation-triangle-fill';
                    stockText = `Low: ${p.stock} ${p.unit}`;
                }

                const col = document.createElement('div');
                // Highly responsive: 1 col on xs, 2 cols on sm/md/lg/xl, 3 cols on xxl
                col.className = 'col-12 col-sm-6 col-md-6 col-xl-6 col-xxl-4 mb-2';

                col.innerHTML = `
                    <div class="pos-product-card ${isOut ? 'card-out-of-stock' : ''}" data-product-id="${p.id}">
                        <div>
                            <div class="d-flex justify-content-between align-items-center mb-1">
                                <span class="pos-card-code-badge">${p.code}</span>
                                <span class="pos-stock-pill ${stockClass}">
                                    <i class="bi ${stockIcon}"></i> ${stockText}
                                </span>
                            </div>
                            <div class="pos-card-title" title="${p.name}">${p.name}</div>
                            <div class="pos-card-meta">
                                <span class="badge bg-light text-secondary border px-2 py-1">${p.category_name}</span>
                                <span>&bull;</span>
                                <span class="text-muted fw-semibold">${p.unit}</span>
                            </div>
                        </div>
                        <div class="pos-card-price-row">
                            <div>
                                <div class="pos-card-price">₹${price.toFixed(2)} <small>/${p.unit}</small></div>
                                ${isWholesaleMode ? '<span class="badge bg-warning bg-opacity-25 text-dark fw-bold" style="font-size:0.65rem;">Wholesale</span>' : ''}
                            </div>
                            <button type="button" class="pos-add-btn add-to-cart-btn ${isOut ? 'disabled' : ''}" data-product-id="${p.id}">
                                <i class="bi bi-plus-lg"></i> Add
                            </button>
                        </div>
                    </div>
                `;
                gridContainer.appendChild(col);
            });

            bindProductCardEvents(gridContainer);
        }

        function renderListView(items, filterText) {
            if (!listContainer) return;
            listContainer.innerHTML = '';

            if (items.length === 0) {
                listContainer.innerHTML = `
                    <div class="text-center py-5 text-muted">
                        <i class="bi bi-search fs-2 d-block mb-2 text-muted opacity-50"></i>
                        <p class="mb-0 fw-semibold">No products found matching "${filterText}"</p>
                    </div>
                `;
                return;
            }

            items.forEach(p => {
                const price = isWholesaleMode ? p.wholesale_price : p.retail_price;
                const isOut = p.stock <= 0;
                const isLow = p.stock > 0 && p.stock <= 10;
                
                let stockClass = 'in-stock';
                let stockText = `${p.stock} ${p.unit}`;

                if (isOut) {
                    stockClass = 'out-of-stock';
                    stockText = '0 left';
                } else if (isLow) {
                    stockClass = 'low-stock';
                    stockText = `${p.stock} ${p.unit}`;
                }

                const row = document.createElement('div');
                row.className = `pos-product-list-row ${isOut ? 'card-out-of-stock' : ''}`;
                row.setAttribute('data-product-id', p.id);

                row.innerHTML = `
                    <div class="d-flex align-items-center gap-2 flex-grow-1 me-2 overflow-hidden">
                        <span class="pos-card-code-badge flex-shrink-0">${p.code}</span>
                        <div class="text-truncate">
                            <div class="fw-bold small text-pine text-truncate mb-0" title="${p.name}">${p.name}</div>
                            <div class="text-muted" style="font-size: 0.72rem;">${p.category_name} &bull; ${p.unit}</div>
                        </div>
                    </div>
                    <div class="d-flex align-items-center gap-2 flex-shrink-0">
                        <span class="pos-stock-pill ${stockClass}" style="font-size: 0.7rem;">${stockText}</span>
                        <div class="text-end" style="min-width: 75px;">
                            <div class="fw-bold text-pine small">₹${price.toFixed(2)}</div>
                            <small class="text-muted" style="font-size: 0.65rem;">/${p.unit}</small>
                        </div>
                        <button type="button" class="pos-add-btn add-to-cart-btn ${isOut ? 'disabled' : ''} px-2 py-1" data-product-id="${p.id}" title="Add to cart">
                            <i class="bi bi-plus-lg"></i>
                        </button>
                    </div>
                `;
                listContainer.appendChild(row);
            });

            bindProductCardEvents(listContainer);
        }

        function bindProductCardEvents(container) {
            container.querySelectorAll('.pos-product-card, .pos-product-list-row').forEach(card => {
                card.addEventListener('click', function (e) {
                    if (e.target.closest('button')) return; // handled by button
                    const pId = parseInt(this.getAttribute('data-product-id'), 10);
                    addToCart(pId);
                });
            });

            container.querySelectorAll('.add-to-cart-btn').forEach(btn => {
                btn.addEventListener('click', function (e) {
                    e.stopPropagation();
                    const pId = parseInt(this.getAttribute('data-product-id'), 10);
                    addToCart(pId);
                });
            });
        }

        if (searchInput) {
            searchInput.addEventListener('input', function () {
                renderCatalog(this.value, activeCategoryId);
            });

            // Barcode Enter key handling
            searchInput.addEventListener('keydown', function (e) {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    const val = this.value.trim().toLowerCase();
                    const match = products.find(p => (p.sku && p.sku.toLowerCase() === val) || p.code.toLowerCase() === val);
                    if (match) {
                        addToCart(match.id);
                        this.value = '';
                        renderCatalog('', activeCategoryId);
                    }
                }
            });
        }

        if (clearSearchBtn) {
            clearSearchBtn.addEventListener('click', function () {
                if (searchInput) {
                    searchInput.value = '';
                    searchInput.focus();
                    renderCatalog('', activeCategoryId);
                }
            });
        }

        if (categoryFilter) {
            categoryFilter.addEventListener('change', function () {
                activeCategoryId = this.value;
                renderCatalog(searchInput ? searchInput.value : '', this.value);
            });
        }

        renderCatalog();
        window.reRenderCatalog = renderCatalog;
    }

    /**
     * Add product to POS Cart
     */
    function addToCart(productId) {
        const product = products.find(p => p.id === productId);
        if (!product) return;

        if (product.stock <= 0) {
            alert(`"${product.name}" is currently OUT OF STOCK!`);
            return;
        }

        const existing = cart.find(item => item.product.id === productId);
        if (existing) {
            const nextQty = existing.quantity + 1.0;
            if (nextQty > product.stock) {
                alert(`Cannot add more! Available stock is ${product.stock} ${product.unit}.`);
                return;
            }
            existing.quantity = nextQty;
        } else {
            const price = isWholesaleMode ? product.wholesale_price : product.retail_price;
            cart.push({
                product: product,
                quantity: 1.0,
                unit_price: price,
                discount_amount: 0.0
            });
        }

        renderCart();
    }

    /**
     * Render items in Cart table and update summaries
     */
    function renderCart() {
        const tbody = document.getElementById('cartTableBody');
        const countBadge = document.getElementById('cartItemsCount');
        const mobileCountBadge = document.getElementById('mobileCartCount');
        const floatingBar = document.getElementById('posMobileFloatingBar');

        if (!tbody) return;

        if (cart.length === 0) {
            tbody.innerHTML = `
                <tr id="cartEmptyRow">
                    <td colspan="5" class="text-center py-5 text-muted">
                        <div class="py-3">
                            <i class="bi bi-cart3 fs-1 d-block mb-2 text-muted opacity-50"></i>
                            <p class="mb-1 fw-semibold">Your bill cart is empty</p>
                            <small class="text-muted">Click any product or scan barcode to add</small>
                        </div>
                    </td>
                </tr>
            `;
            if (countBadge) countBadge.textContent = '0 items';
            if (mobileCountBadge) mobileCountBadge.textContent = '0';
            if (floatingBar) floatingBar.classList.remove('show');
            updateFinancials();
            return;
        }

        const totalItemsCount = cart.length;
        if (countBadge) countBadge.textContent = `${totalItemsCount} item${totalItemsCount > 1 ? 's' : ''}`;
        if (mobileCountBadge) mobileCountBadge.textContent = totalItemsCount;
        if (floatingBar) floatingBar.classList.add('show');

        tbody.innerHTML = '';

        cart.forEach((item, index) => {
            const tr = document.createElement('tr');
            tr.className = 'align-middle';

            const p = item.product;
            const lineSubtotal = (item.quantity * item.unit_price) - item.discount_amount;
            const lineGst = (lineSubtotal * p.gst_percentage) / 100;
            const lineTotal = lineSubtotal + lineGst;
            const remaining = p.stock - item.quantity;

            tr.innerHTML = `
                <td class="ps-3 py-2">
                    <div class="fw-bold small text-pine text-truncate" style="max-width: 140px;" title="${p.name}">${p.name}</div>
                    <div class="text-muted d-flex align-items-center gap-1" style="font-size: 0.70rem;">
                        <span class="badge bg-light text-dark border p-1" style="font-size: 0.65rem;">${p.code}</span>
                        <span class="${remaining < 0 ? 'text-danger' : 'text-success'} fw-semibold">
                            ${remaining.toFixed(2)} ${p.unit} left
                        </span>
                    </div>
                </td>
                <td class="py-2 text-center" style="width: 140px;">
                    <div class="pos-qty-stepper mx-auto">
                        <button type="button" class="pos-step-btn pos-step-minus" data-index="${index}" title="Decrease quantity">-</button>
                        <input type="number" 
                               step="${p.is_cut_to_length ? '0.1' : '1'}" 
                               min="${p.is_cut_to_length ? '0.1' : '1'}" 
                               max="${p.stock}" 
                               class="pos-qty-val cart-qty-input" 
                               value="${item.quantity}" 
                               data-index="${index}">
                        <span class="pos-qty-unit-tag">${p.unit}</span>
                        <button type="button" class="pos-step-btn pos-step-plus" data-index="${index}" title="Increase quantity">+</button>
                    </div>
                </td>
                <td class="py-2 text-center" style="width: 90px;">
                    <input type="number" 
                           step="0.01" 
                           min="0" 
                           class="form-control form-control-sm text-center cart-price-input fw-semibold px-1 py-1" 
                           style="font-size: 0.82rem;"
                           value="${item.unit_price.toFixed(2)}" 
                           data-index="${index}">
                    <span class="badge bg-light text-muted border mt-1" style="font-size: 0.65rem;">+${p.gst_percentage}% GST</span>
                </td>
                <td class="py-2 text-end pe-3 fw-bold text-pine" style="width: 80px; font-size: 0.88rem;">
                    ₹<span class="cart-line-total">${lineTotal.toFixed(2)}</span>
                </td>
                <td class="py-2 text-end pe-2" style="width: 35px;">
                    <button type="button" class="btn btn-sm btn-link text-danger p-0 cart-remove-btn" data-index="${index}" title="Remove item">
                        <i class="bi bi-x-circle fs-5"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        // Event listeners for quantity changes via typing
        tbody.querySelectorAll('.cart-qty-input').forEach(input => {
            input.addEventListener('input', function () {
                const idx = parseInt(this.getAttribute('data-index'), 10);
                let val = parseFloat(this.value);
                if (isNaN(val) || val <= 0) val = cart[idx].product.is_cut_to_length ? 0.1 : 1.0;

                const prod = cart[idx].product;
                if (val > prod.stock) {
                    alert(`Maximum available stock for ${prod.name} is ${prod.stock} ${prod.unit}!`);
                    val = prod.stock;
                    this.value = val;
                }
                cart[idx].quantity = val;
                updateLineDisplay(idx);
                updateFinancials();
            });
        });

        // Stepper Plus Button
        tbody.querySelectorAll('.pos-step-plus').forEach(btn => {
            btn.addEventListener('click', function (e) {
                e.preventDefault();
                const idx = parseInt(this.getAttribute('data-index'), 10);
                const prod = cart[idx].product;
                const step = prod.is_cut_to_length ? 0.5 : 1.0;
                let nextVal = parseFloat((cart[idx].quantity + step).toFixed(2));
                if (nextVal > prod.stock) {
                    alert(`Maximum available stock for ${prod.name} is ${prod.stock} ${prod.unit}!`);
                    nextVal = prod.stock;
                }
                cart[idx].quantity = nextVal;
                renderCart();
            });
        });

        // Stepper Minus Button
        tbody.querySelectorAll('.pos-step-minus').forEach(btn => {
            btn.addEventListener('click', function (e) {
                e.preventDefault();
                const idx = parseInt(this.getAttribute('data-index'), 10);
                const prod = cart[idx].product;
                const step = prod.is_cut_to_length ? 0.5 : 1.0;
                let nextVal = parseFloat((cart[idx].quantity - step).toFixed(2));
                const minVal = prod.is_cut_to_length ? 0.1 : 1.0;
                if (nextVal < minVal) {
                    // Remove if reduced past minimum
                    cart.splice(idx, 1);
                    renderCart();
                    return;
                }
                cart[idx].quantity = nextVal;
                renderCart();
            });
        });

        // Event listeners for rate changes
        tbody.querySelectorAll('.cart-price-input').forEach(input => {
            input.addEventListener('input', function () {
                const idx = parseInt(this.getAttribute('data-index'), 10);
                let val = parseFloat(this.value);
                if (isNaN(val) || val < 0) val = 0.0;
                cart[idx].unit_price = val;
                updateLineDisplay(idx);
                updateFinancials();
            });
        });

        // Event listeners for remove
        tbody.querySelectorAll('.cart-remove-btn').forEach(btn => {
            btn.addEventListener('click', function () {
                const idx = parseInt(this.getAttribute('data-index'), 10);
                cart.splice(idx, 1);
                renderCart();
            });
        });

        updateFinancials();
    }

    function updateLineDisplay(idx) {
        const item = cart[idx];
        if (!item) return;
        const lineSubtotal = (item.quantity * item.unit_price) - item.discount_amount;
        const lineGst = (lineSubtotal * item.product.gst_percentage) / 100;
        const lineTotal = lineSubtotal + lineGst;

        const tbody = document.getElementById('cartTableBody');
        const rows = tbody.querySelectorAll('tr');
        if (rows[idx]) {
            const totalSpan = rows[idx].querySelector('.cart-line-total');
            if (totalSpan) totalSpan.textContent = lineTotal.toFixed(2);
        }
    }

    /**
     * Compute subtotal, taxes, discount, round off, final amount & change
     */
    function updateFinancials() {
        let subtotal = 0.0;
        let totalGst = 0.0;

        cart.forEach(item => {
            const lineSub = (item.quantity * item.unit_price) - item.discount_amount;
            const lineTax = (lineSub * item.product.gst_percentage) / 100;
            subtotal += lineSub;
            totalGst += lineTax;
        });

        const discountTypeSelect = document.getElementById('posDiscountType');
        const discountRateInput = document.getElementById('posDiscountRate');

        const discType = discountTypeSelect ? discountTypeSelect.value : 'FIXED';
        const discRate = discountRateInput ? parseFloat(discountRateInput.value) || 0 : 0;

        let totalDiscount = 0.0;
        if (discType === 'PERCENTAGE') {
            totalDiscount = (subtotal * discRate) / 100;
        } else {
            totalDiscount = discRate;
        }
        if (totalDiscount > subtotal) totalDiscount = subtotal;

        const taxableAmount = Math.max(0, subtotal - totalDiscount);
        const grossTotal = taxableAmount + totalGst;
        const finalAmount = Math.round(grossTotal);
        const roundOff = finalAmount - grossTotal;

        // Update UI summary labels
        const subtotalEl = document.getElementById('posSubtotalDisplay');
        const discountEl = document.getElementById('posDiscountDisplay');
        const taxEl = document.getElementById('posTaxDisplay');
        const roundOffEl = document.getElementById('posRoundOffDisplay');
        const grandTotalEl = document.getElementById('posGrandTotalDisplay');
        const paidInput = document.getElementById('posPaidAmount');
        const changeDisplay = document.getElementById('posChangeDisplay');
        const balanceDisplay = document.getElementById('posBalanceDisplay');
        const mobileTotalEl = document.getElementById('mobileCartTotal');
        const floatingTotalEl = document.getElementById('floatingCartTotal');
        const floatingSummaryEl = document.getElementById('floatingCartSummary');

        if (subtotalEl) subtotalEl.textContent = `₹${subtotal.toFixed(2)}`;
        if (discountEl) discountEl.textContent = `-₹${totalDiscount.toFixed(2)}`;
        if (taxEl) taxEl.textContent = `+₹${totalGst.toFixed(2)}`;
        if (roundOffEl) roundOffEl.textContent = `₹${roundOff.toFixed(2)}`;
        if (grandTotalEl) grandTotalEl.textContent = `₹${finalAmount.toFixed(2)}`;
        if (mobileTotalEl) mobileTotalEl.textContent = `₹${finalAmount.toFixed(2)}`;
        if (floatingTotalEl) floatingTotalEl.textContent = `₹${finalAmount.toFixed(2)}`;
        if (floatingSummaryEl) floatingSummaryEl.textContent = `${cart.length} Item${cart.length > 1 ? 's' : ''} in Cart`;

        // Calculate Paid and Balance / Change
        const paymentModeSelect = document.getElementById('posPaymentMethod');
        const mode = paymentModeSelect ? paymentModeSelect.value : 'CASH';

        let paid = 0.0;
        if (paidInput) {
            paid = parseFloat(paidInput.value);
            if (isNaN(paid)) {
                paid = (mode === 'CREDIT') ? 0.0 : finalAmount;
            }
        }

        let change = 0.0;
        let balanceDue = 0.0;

        if (paid >= finalAmount) {
            change = paid - finalAmount;
            balanceDue = 0.0;
        } else {
            change = 0.0;
            balanceDue = finalAmount - paid;
        }

        if (changeDisplay) changeDisplay.textContent = `₹${change.toFixed(2)}`;
        if (balanceDisplay) balanceDisplay.textContent = `₹${balanceDue.toFixed(2)}`;

        // Sync hidden form payload
        const payloadInput = document.getElementById('cartItemsPayload');
        if (payloadInput) {
            const formattedPayload = cart.map(item => ({
                product_id: item.product.id,
                quantity: item.quantity,
                unit_price: item.unit_price,
                discount_amount: item.discount_amount
            }));
            payloadInput.value = JSON.stringify(formattedPayload);
        }
    }

    /**
     * Customer Selection & Wholesale pricing logic
     */
    function initCustomerSelect() {
        const customerSelect = document.getElementById('customerSelect');
        const customerNameInput = document.getElementById('customerNameInput');
        const customerPhoneInput = document.getElementById('customerPhoneInput');
        const customerAddressInput = document.getElementById('customerAddressInput');
        const customerGstinInput = document.getElementById('customerGstinInput');
        const wholesaleBadge = document.getElementById('wholesaleStatusBadge');

        if (!customerSelect) return;

        customerSelect.addEventListener('change', function () {
            triggerCustomerChange(this);
        });

        // Quick Clear Customer (reset to Walk-in)
        const clearCustomerBtn = document.getElementById('clearCustomerBtn');
        if (clearCustomerBtn) {
            clearCustomerBtn.addEventListener('click', function () {
                customerSelect.value = '';
                if (customerNameInput) customerNameInput.value = 'Walk-in Customer';
                if (customerPhoneInput) customerPhoneInput.value = '';
                if (customerAddressInput) customerAddressInput.value = '';
                if (customerGstinInput) customerGstinInput.value = '';
                isWholesaleMode = false;
                if (wholesaleBadge) wholesaleBadge.style.display = 'none';
                applyPricingMode();
            });
        }
    }

    function triggerCustomerChange(selectEl) {
        const selectedOption = selectEl.options[selectEl.selectedIndex];
        const customerNameInput = document.getElementById('customerNameInput');
        const customerPhoneInput = document.getElementById('customerPhoneInput');
        const customerAddressInput = document.getElementById('customerAddressInput');
        const customerGstinInput = document.getElementById('customerGstinInput');
        const wholesaleBadge = document.getElementById('wholesaleStatusBadge');
        const wholesaleHidden = document.getElementById('isWholesaleBillHidden');

        if (!selectedOption || !selectedOption.value) {
            // Walk-in mode
            if (customerNameInput) customerNameInput.value = 'Walk-in Customer';
            if (customerPhoneInput) customerPhoneInput.value = '';
            if (customerAddressInput) customerAddressInput.value = '';
            if (customerGstinInput) customerGstinInput.value = '';
            isWholesaleMode = false;
            if (wholesaleBadge) wholesaleBadge.style.display = 'none';
            if (wholesaleHidden) wholesaleHidden.value = 'false';
            applyPricingMode();
            return;
        }

        const isWholesale = selectedOption.getAttribute('data-is-wholesale') === 'true';
        const name = selectedOption.getAttribute('data-name');
        const mobile = selectedOption.getAttribute('data-mobile');
        const address = selectedOption.getAttribute('data-address');
        const gstin = selectedOption.getAttribute('data-gstin');

        if (customerNameInput) customerNameInput.value = name || '';
        if (customerPhoneInput) customerPhoneInput.value = mobile || '';
        if (customerAddressInput) customerAddressInput.value = address || '';
        if (customerGstinInput) customerGstinInput.value = gstin || '';

        isWholesaleMode = isWholesale;
        if (wholesaleBadge) {
            wholesaleBadge.style.display = isWholesaleMode ? 'inline-block' : 'none';
        }
        if (wholesaleHidden) {
            wholesaleHidden.value = isWholesaleMode ? 'true' : 'false';
        }

        applyPricingMode();
    }

    /**
     * Apply Wholesale vs Retail price across existing cart and catalog
     */
    function applyPricingMode() {
        cart.forEach(item => {
            item.unit_price = isWholesaleMode ? item.product.wholesale_price : item.product.retail_price;
        });
        renderCart();
        if (window.reRenderCatalog) {
            const searchInput = document.getElementById('posProductSearch');
            window.reRenderCatalog(searchInput ? searchInput.value : '', activeCategoryId);
        }
    }

    /**
     * Discount and Payment Handlers
     */
    function initDiscountAndPaymentEvents() {
        const discType = document.getElementById('posDiscountType');
        const discRate = document.getElementById('posDiscountRate');
        const payMethod = document.getElementById('posPaymentMethod');
        const paidAmount = document.getElementById('posPaidAmount');
        const quickExactBtn = document.getElementById('quickExactPayBtn');
        const quickClearCartBtn = document.getElementById('clearCartBtn');

        if (discType) discType.addEventListener('change', updateFinancials);
        if (discRate) discRate.addEventListener('input', updateFinancials);

        if (payMethod) {
            payMethod.addEventListener('change', function () {
                const grandTotalEl = document.getElementById('posGrandTotalDisplay');
                const grandVal = grandTotalEl ? parseFloat(grandTotalEl.textContent.replace('₹', '')) || 0 : 0;
                if (this.value === 'CREDIT') {
                    if (paidAmount) paidAmount.value = '0.00';
                } else {
                    if (paidAmount && (!paidAmount.value || parseFloat(paidAmount.value) === 0)) {
                        paidAmount.value = grandVal.toFixed(2);
                    }
                }
                updateFinancials();
            });
        }

        if (paidAmount) paidAmount.addEventListener('input', updateFinancials);

        if (quickExactBtn) {
            quickExactBtn.addEventListener('click', function () {
                const grandTotalEl = document.getElementById('posGrandTotalDisplay');
                const grandVal = grandTotalEl ? parseFloat(grandTotalEl.textContent.replace('₹', '')) || 0 : 0;
                if (paidAmount) {
                    paidAmount.value = grandVal.toFixed(2);
                    updateFinancials();
                }
            });
        }

        if (quickClearCartBtn) {
            quickClearCartBtn.addEventListener('click', function () {
                if (cart.length > 0 && confirm('Are you sure you want to clear all products from the cart?')) {
                    cart = [];
                    renderCart();
                }
            });
        }

        // Validate submission before checkout
        const posForm = document.getElementById('posCheckoutForm');
        if (posForm) {
            posForm.addEventListener('submit', function (e) {
                if (cart.length === 0) {
                    e.preventDefault();
                    alert("Please add at least one product to the invoice cart!");
                    return false;
                }
                return true;
            });
        }
    }

    function initCartEvents() {
        // Reserved for future keyboard shortcuts (e.g. F2 to pay)
    }

})();
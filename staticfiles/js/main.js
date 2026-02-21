// Foodplaas Main JavaScript - HKO-001 Kuwait
// Version 2.1 - Fixed Initialization & URL Handling

// Ensure jQuery is loaded
if (typeof jQuery === 'undefined') {
    console.error('jQuery is not loaded! Please check your base.html');
} else {
    console.log('jQuery loaded successfully');
}

// ==================== CSRF PROTECTION ====================
(function() {
    'use strict';

    let csrfTokenCache = null;
    const CSRF_COOKIE_NAME = 'csrftoken';

    window.getCSRFToken = function() {
        if (csrfTokenCache) return csrfTokenCache;

        csrfTokenCache = $('input[name="csrfmiddlewaretoken"]').val();

        if (!csrfTokenCache) {
            csrfTokenCache = $('meta[name="csrf-token"]').attr('content');
        }

        if (!csrfTokenCache) {
            csrfTokenCache = window.getCookie(CSRF_COOKIE_NAME);
        }

        return csrfTokenCache;
    };

    window.getCookie = function(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    };

    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", window.getCSRFToken());
            }
        },
        cache: false,
        timeout: 30000
    });

    $(document).ajaxError(function(event, jqxhr, settings, thrownError) {
        console.error('AJAX Error:', {
            url: settings.url,
            status: jqxhr.status,
            error: thrownError
        });

        if (jqxhr.status === 403) {
            window.showToast('error', 'Session expired. Please refresh the page.', 5000);
        } else if (jqxhr.status === 500) {
            window.showToast('error', 'Server error. Please try again later.', 5000);
        }
    });
})();

// ==================== CURRENCY & LOCALIZATION ====================
const KUWAIT_CURRENCY = {
    symbol: { ar: 'د.ك', en: 'KD' },
    decimals: 3,
    precision: 1000
};

window.formatCurrencyArabic = function(amount) {
    const lang = document.documentElement.lang || 'ar';
    const symbol = KUWAIT_CURRENCY.symbol[lang] || KUWAIT_CURRENCY.symbol.ar;
    const formattedAmount = parseFloat(amount).toFixed(KUWAIT_CURRENCY.decimals);
    return `${symbol} ${formattedAmount}`;
};

window.parseCurrency = function(text) {
    const cleaned = String(text)
        .replace(/[د.كKD\s,]/g, '')
        .replace(/٫/g, '.');
    return parseFloat(cleaned) || 0;
};

// ==================== CART MANAGEMENT ====================
const CART_STORAGE = {
    KEY: 'foodplaas_cart_data',
    TIMEOUT: 30000,

    get: function() {
        try {
            const data = sessionStorage.getItem(this.KEY);
            if (!data) return null;
            const parsed = JSON.parse(data);
            const now = Date.now();
            if (now - parsed.timestamp > this.TIMEOUT) {
                this.clear();
                return null;
            }
            return parsed;
        } catch (e) {
            console.warn('Failed to read cart cache:', e);
            return null;
        }
    },

    set: function(data) {
        try {
            const cacheData = { ...data, timestamp: Date.now() };
            sessionStorage.setItem(this.KEY, JSON.stringify(cacheData));
        } catch (e) {
            console.warn('Failed to cache cart data:', e);
        }
    },

    clear: function() {
        try {
            sessionStorage.removeItem(this.KEY);
        } catch (e) {
            console.warn('Failed to clear cart cache:', e);
        }
    },

    sync: function() {
        window.addEventListener('storage', (event) => {
            if (event.key === this.KEY) {
                this.updateUI();
            }
        });
    },

    updateUI: function() {
        const data = this.get();
        if (data) {
            $('.cart-badge, #cart-count').text(data.count || 0);
        }
    }
};

// ==================== CART FUNCTIONS ====================
window.updateCartBadge = function() {
    const cached = CART_STORAGE.get();
    if (cached) {
        $('.cart-badge, #cart-count').text(cached.count || 0);
        return Promise.resolve(cached.count);
    }

    return $.getJSON('/orders/cart/count/')
        .then(response => {
            const count = response.count || 0;
            CART_STORAGE.set({ count });
            $('.cart-badge, #cart-count').text(count);
            return count;
        })
        .catch(() => {
            $('.cart-badge, #cart-count').text('0');
            return 0;
        });
};

window.updateCartTotal = function() {
    let total = 0;
    $('.cart-subtotal').each(function() {
        const subtotal = window.parseCurrency($(this).text());
        total = Math.round((total + subtotal) * KUWAIT_CURRENCY.precision) / KUWAIT_CURRENCY.precision;
    });
    $('#cart-total').text(window.formatCurrencyArabic(total));
};

// ==================== ADD TO CART FUNCTION ====================
window.addToCart = function(productId, productName, quantity = 1) {
    console.log('Adding to cart:', { productId, productName, quantity });
    
    // Try to get URL from data attribute first (more secure)
    const $btn = $(`.add-to-cart-btn[data-product-id="${productId}"]`);
    let url = $btn.data('url');
    
    // Fallback to hardcoded URL pattern
    if (!url) {
        url = '/orders/cart/add/' + productId + '/';
    }
    
    return $.ajax({
        url: url,
        method: 'POST',
        data: { quantity: quantity },
        headers: { 'X-CSRFToken': window.getCSRFToken() }
    })
    .done(response => {
        if (response.success) {
            CART_STORAGE.clear();
            window.updateCartBadge();
            window.showToast('success', `${productName} added to cart!`);
            return response;
        }
    })
    .fail(xhr => {
        console.error('Add to cart failed:', xhr);
        window.showToast('error', 'Failed to add product to cart');
        throw xhr;
    });
};

// ==================== TOAST NOTIFICATION ====================
window.showToast = function(type, message, duration = 3000) {
    const lang = document.documentElement.lang || 'ar';
    const isRTL = lang === 'ar';

    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed p-3';
        container.style.cssText = `
            top: 20px;
            ${isRTL ? 'left: 20px;' : 'right: 20px;'}
            z-index: 9999;
        `;
        document.body.appendChild(container);
    }

    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.id = toastId;
    toast.className = `toast align-items-center text-bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');

    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };

    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="fas ${icons[type] || 'fa-info-circle'} me-2"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto"
                    data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;

    container.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast, { animation: true, autohide: true, delay: duration });
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
    return toastId;
};

// ==================== LOADING INDICATOR ====================
window.showLoading = function(selector = 'body') {
    let spinner = $('#loading-spinner');
    if (spinner.length === 0) {
        const spinnerHtml = `
            <div id="loading-spinner" class="loading-overlay" style="position:fixed; top:0; left:0; width:100%; height:100%; background:rgba(255,255,255,0.8); display:flex; justify-content:center; align-items:center; z-index:99999;">
                <div class="spinner-border text-success" role="status" style="width:3rem; height:3rem;">
                    <span class="visually-hidden">Loading...</span>
                </div>
            </div>
        `;
        $(selector).append(spinnerHtml);
    }
    $('#loading-spinner').show();
};

window.hideLoading = function() {
    $('#loading-spinner').hide();
};

// ==================== INITIALIZATION ====================
$(document).ready(function() {
    'use strict';
    
    console.log('Document ready - Initializing Foodplaas JS v2.1');
    
    // Initialize cart badge
    if (typeof window.updateCartBadge === 'function') {
        window.updateCartBadge();
    }
    
    // Initialize tooltips
    try {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
    } catch (e) {
        console.warn('Tooltips initialization failed:', e);
    }
    
    // Initialize popovers
    try {
        const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
        popoverTriggerList.map(popoverTriggerEl => new bootstrap.Popover(popoverTriggerEl));
    } catch (e) {
        console.warn('Popovers initialization failed:', e);
    }
    
    // Auto-dismiss alerts
    setTimeout(() => {
        $('.alert:not(.alert-permanent)').fadeTo(500, 0).slideUp(500, function() {
            $(this).remove();
        });
    }, 5000);
    
    // Initialize add to cart buttons - with data-url support
    $(document).on('click', '.add-to-cart-btn', function(e) {
        e.preventDefault();
        const $btn = $(this);
        const productId = $btn.data('product-id');
        const productName = $btn.data('product-name');
        const quantity = $btn.data('quantity') || 1;
        
        window.addToCart(productId, productName, quantity).catch(() => {});
    });
    
    // Cart quantity updates
    $(document).on('change', '.cart-quantity', function() {
        const itemId = $(this).data('item-id');
        let quantity = Math.max(1, parseInt($(this).val()) || 1);
        const price = parseFloat($(this).data('price'));
        
        const subtotal = (price * quantity).toFixed(KUWAIT_CURRENCY.decimals);
        $('#subtotal-' + itemId).text(window.formatCurrencyArabic(subtotal));
        
        if (typeof window.updateCartTotal === 'function') {
            window.updateCartTotal();
        }
        CART_STORAGE.clear();
    });
    
    // Remove cart item
    $(document).on('click', '.remove-cart-item', function(e) {
        e.preventDefault();
        const itemId = $(this).data('item-id');
        const $row = $(this).closest('.cart-item, tr');
        
        $.ajax({
            url: '/orders/cart/remove/' + itemId + '/',
            method: 'POST',
            headers: { 'X-CSRFToken': window.getCSRFToken() },
            success: function(response) {
                if (response.success) {
                    $row.fadeOut(300, function() { $(this).remove(); });
                    CART_STORAGE.clear();
                    window.updateCartBadge();
                    if (typeof window.updateCartTotal === 'function') {
                        window.updateCartTotal();
                    }
                    window.showToast('success', 'Item removed from cart');
                }
            },
            error: function() {
                window.showToast('error', 'Failed to remove item');
            }
        });
    });
    
    // Product image gallery
    $(document).on('click', '.product-thumbnail', function() {
        const mainImage = $(this).data('image');
        $('.product-main-image').attr('src', mainImage);
        $('.product-thumbnail').removeClass('active');
        $(this).addClass('active');
    });
    
    // Rating stars
    $(document).on('click', '.rating-stars i', function() {
        const rating = $(this).data('rating');
        $(this).parent().find('i').each(function(index) {
            if (index < rating) {
                $(this).removeClass('far').addClass('fas text-warning');
            } else {
                $(this).removeClass('fas text-warning').addClass('far');
            }
        });
        $('#rating-input').val(rating);
    });
    
    // Sync cart across tabs
    CART_STORAGE.sync();
    
    // Initialize RTL charts
    if (typeof Chart !== 'undefined') {
        try {
            window.initializeRTLCharts();
        } catch (e) {
            console.warn('RTL charts initialization failed:', e);
        }
    }
    
    console.log('Foodplaas JS initialization complete');
});

// ==================== RTL CHART CONFIGURATION ====================
window.initializeRTLCharts = function() {
    const lang = document.documentElement.lang || 'ar';
    const isRTL = lang === 'ar';

    if (isRTL && typeof Chart !== 'undefined') {
        Chart.defaults.font.family = 'Cairo, Arial, sans-serif';
        Chart.defaults.rtl = true;
        Chart.defaults.plugins.legend.position = 'left';
        Chart.defaults.plugins.legend.rtl = true;
        Chart.defaults.plugins.tooltip.titleAlign = 'right';
        Chart.defaults.plugins.tooltip.bodyAlign = 'right';
        Chart.defaults.plugins.tooltip.footerAlign = 'right';
        
        if (Chart.instances) {
            Chart.instances.forEach(chart => {
                chart.options.rtl = true;
                chart.update();
            });
        }
    }
};

// ==================== ANALYTICS FILTER ====================
class AnalyticsFilter {
    constructor() {
        this.filters = { dateRange: null, userType: 'all', category: 'all', sortBy: 'date_desc' };
        this.init();
    }
    
    init() {
        this.initDateRangePicker();
        $('#filter-user-type, #filter-category, #filter-sort').on('change', () => this.applyFilters());
        $('#export-csv').on('click', () => this.exportData('csv'));
        $('#export-pdf').on('click', () => this.exportData('pdf'));
    }
    
    initDateRangePicker() {
        const lang = document.documentElement.lang || 'ar';
        const isRTL = lang === 'ar';
        
        if ($.fn.daterangepicker) {
            $('#analytics-date-range').daterangepicker({
                locale: {
                    format: 'DD/MM/YYYY',
                    separator: ' - ',
                    applyLabel: isRTL ? 'تطبيق' : 'Apply',
                    cancelLabel: isRTL ? 'إلغاء' : 'Cancel',
                    firstDay: isRTL ? 6 : 0
                },
                opens: isRTL ? 'left' : 'right',
                autoApply: true,
                startDate: moment().subtract(30, 'days'),
                endDate: moment()
            }, (start, end) => {
                this.filters.dateRange = { start: start.format('YYYY-MM-DD'), end: end.format('YYYY-MM-DD') };
                this.applyFilters();
            });
        }
    }
    
    applyFilters() {
        const filters = {
            ...this.filters,
            user_type: $('#filter-user-type').val(),
            category: $('#filter-category').val(),
            sort_by: $('#filter-sort').val()
        };
        
        window.showLoading();
        
        $.ajax({
            url: '/analytics/filter/',
            method: 'POST',
            data: filters,
            success: (response) => {
                this.updateAnalyticsDisplay(response);
                this.updateCharts(response.chart_data);
                window.hideLoading();
            },
            error: () => {
                window.hideLoading();
                window.showToast('error', 'Failed to apply filters');
            }
        });
    }
    
    updateAnalyticsDisplay(data) {
        $('#total-users').text(data.summary.total_users.toLocaleString());
        $('#active-users').text(data.summary.active_users.toLocaleString());
        $('#total-orders').text(data.summary.total_orders.toLocaleString());
        $('#total-revenue').text(window.formatCurrencyArabic(data.summary.total_revenue));
        this.updateTable(data.users);
    }
    
    updateTable(users) {
        const tbody = $('#analytics-table tbody');
        tbody.empty();
        
        users.forEach(user => {
            tbody.append(`
                <tr>
                    <td>${user.id}</td>
                    <td>${user.name}</td>
                    <td>${user.email}</td>
                    <td>${this.formatDate(user.join_date)}</td>
                    <td>${user.total_orders}</td>
                    <td>${window.formatCurrencyArabic(user.total_spent)}</td>
                    <td><span class="badge bg-${user.status === 'active' ? 'success' : 'warning'}">${user.status}</span></td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary view-details" data-user-id="${user.id}">
                            ${document.documentElement.lang === 'ar' ? 'تفاصيل' : 'Details'}
                        </button>
                    </td>
                </tr>
            `);
        });
        
        $('.view-details').on('click', function() {
            window.showUserDetails($(this).data('user-id'));
        });
    }
    
    formatDate(date) {
        const d = new Date(date);
        const day = String(d.getDate()).padStart(2, '0');
        const month = String(d.getMonth() + 1).padStart(2, '0');
        const year = d.getFullYear();
        return `${day}/${month}/${year}`;
    }
    
    updateCharts(chartData) {
        if (typeof Chart === 'undefined') return;
        this.updateUserGrowthChart(chartData.user_growth);
        this.updateRevenueChart(chartData.revenue);
    }
    
    updateUserGrowthChart(data) {
        const ctx = document.getElementById('user-growth-chart');
        if (!ctx) return;
        
        new Chart(ctx.getContext('2d'), {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: document.documentElement.lang === 'ar' ? 'نمو المستخدمين' : 'User Growth',
                    data: data.values,
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            }
        });
    }
    
    updateRevenueChart(data) {
        const ctx = document.getElementById('revenue-chart');
        if (!ctx) return;
        
        new Chart(ctx.getContext('2d'), {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: document.documentElement.lang === 'ar' ? 'الإيرادات' : 'Revenue',
                    data: data.values,
                    backgroundColor: 'rgba(40, 167, 69, 0.7)',
                    borderColor: '#28a745',
                    borderWidth: 1
                }]
            },
            options: {
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: (context) => window.formatCurrencyArabic(context.raw)
                        }
                    }
                }
            }
        });
    }
    
    exportData(format) {
        const params = new URLSearchParams({ ...this.filters, format: format });
        window.open(`/analytics/export/?${params.toString()}`, '_blank');
    }
}

// ==================== USER DETAILS ====================
window.showUserDetails = function(userId) {
    window.showLoading();
    
    $.get(`/analytics/user/${userId}/`)
        .done(data => {
            $('#user-details-modal .modal-body').html(`
                <div class="row">
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'المعلومات الأساسية' : 'Basic Info'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'الاسم:' : 'Name:'}</strong> ${data.name}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'البريد الإلكتروني:' : 'Email:'}</strong> ${data.email}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'تاريخ الانضمام:' : 'Join Date:'}</strong> ${new Date(data.join_date).toLocaleDateString()}</p>
                    </div>
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'الإحصائيات' : 'Statistics'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'عدد الطلبات:' : 'Total Orders:'}</strong> ${data.total_orders}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'إجمالي الإنفاق:' : 'Total Spent:'}</strong> ${window.formatCurrencyArabic(data.total_spent)}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'متوسط الطلب:' : 'Average Order:'}</strong> ${window.formatCurrencyArabic(data.avg_order)}</p>
                    </div>
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'النشاط' : 'Activity'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'الحالة:' : 'Status:'}</strong>
                            <span class="badge bg-${data.status === 'active' ? 'success' : 'warning'}">${data.status}</span>
                        </p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'آخر زيارة:' : 'Last Visit:'}</strong> ${data.last_visit ? new Date(data.last_visit).toLocaleDateString() : 'N/A'}</p>
                    </div>
                </div>
            `);
            
            const modal = new bootstrap.Modal(document.getElementById('user-details-modal'));
            modal.show();
        })
        .fail(() => window.showToast('error', 'Failed to load user details'))
        .always(() => window.hideLoading());
};

// Export for global use
window.AnalyticsFilter = AnalyticsFilter;

console.log('Foodplaas JS v2.1 loaded successfully');

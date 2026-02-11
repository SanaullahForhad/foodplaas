// Foodplaas Main JavaScript - HKO-001 Kuwait
// Version 2.0 - Enhanced Security & Performance

// CSRF Protection - Global AJAX Setup
(function() {
    'use strict';
    
    // CSRF Token management with caching
    let csrfTokenCache = null;
    const CSRF_COOKIE_NAME = 'csrftoken';
    
    function getCSRFToken() {
        if (csrfTokenCache) return csrfTokenCache;
        
        // Method 1: From Django hidden input
        csrfTokenCache = $('input[name="csrfmiddlewaretoken"]').val();
        
        // Method 2: From meta tag
        if (!csrfTokenCache) {
            csrfTokenCache = $('meta[name="csrf-token"]').attr('content');
        }
        
        // Method 3: From cookies
        if (!csrfTokenCache) {
            csrfTokenCache = getCookie(CSRF_COOKIE_NAME);
        }
        
        // Method 4: Generate if needed (for API calls)
        if (!csrfTokenCache && window.crypto) {
            const array = new Uint8Array(32);
            window.crypto.getRandomValues(array);
            csrfTokenCache = Array.from(array, byte => byte.toString(16).padStart(2, '0')).join('');
        }
        
        return csrfTokenCache;
    }
    
    function getCookie(name) {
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
    }
    
    // Global AJAX setup with CSRF protection
    $.ajaxSetup({
        beforeSend: function(xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", getCSRFToken());
            }
        },
        cache: false, // Prevent browser caching of AJAX responses
        timeout: 30000 // 30 seconds timeout
    });
    
    // Error handling for AJAX
    $(document).ajaxError(function(event, jqxhr, settings, thrownError) {
        console.error('AJAX Error:', {
            url: settings.url,
            status: jqxhr.status,
            error: thrownError
        });
        
        // Show user-friendly error messages
        if (jqxhr.status === 403) {
            showToast('error', 'Session expired. Please refresh the page.', 5000);
        } else if (jqxhr.status === 500) {
            showToast('error', 'Server error. Please try again later.', 5000);
        }
    });
    
    // Expose functions globally
    window.getCSRFToken = getCSRFToken;
    window.getCookie = getCookie;
})();

// ==================== CURRENCY & LOCALIZATION ====================
const KUWAIT_CURRENCY = {
    symbol: {
        ar: 'د.ك',
        en: 'KD'
    },
    decimals: 3,
    precision: 1000 // For fixed-point arithmetic
};

function formatCurrencyArabic(amount) {
    const lang = document.documentElement.lang || 'ar';
    const symbol = KUWAIT_CURRENCY.symbol[lang] || KUWAIT_CURRENCY.symbol.ar;
    const formattedAmount = parseFloat(amount).toFixed(KUWAIT_CURRENCY.decimals);
    
    return lang === 'ar' 
        ? `${symbol} ${formattedAmount}`
        : `${symbol} ${formattedAmount}`;
}

function parseCurrency(text) {
    // Remove currency symbols, spaces, and Arabic formatting
    const cleaned = String(text)
        .replace(/[د.كKD\s,]/g, '')
        .replace(/٫/g, '.'); // Replace Arabic decimal separator
    
    return parseFloat(cleaned) || 0;
}

// ==================== CART MANAGEMENT WITH CACHE ====================
const CART_STORAGE = {
    KEY: 'foodplaas_cart_data',
    TIMEOUT: 30000, // 30 seconds
    
    get: function() {
        try {
            const data = sessionStorage.getItem(this.KEY);
            if (!data) return null;
            
            const parsed = JSON.parse(data);
            const now = Date.now();
            
            // Check if cache is still valid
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
            const cacheData = {
                ...data,
                timestamp: Date.now()
            };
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
    
    // Sync across tabs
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

// ==================== DATE & TIME UTILITIES ====================
const DATE_FORMATS = {
    ar: {
        date: 'dd/mm/yyyy',
        time: 'hh:mm:ss',
        datetime: 'dd/mm/yyyy hh:mm:ss',
        monthNames: ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 
                     'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
    },
    en: {
        date: 'mm/dd/yyyy',
        time: 'hh:mm:ss',
        datetime: 'mm/dd/yyyy hh:mm:ss',
        monthNames: ['January', 'February', 'March', 'April', 'May', 'June',
                     'July', 'August', 'September', 'October', 'November', 'December']
    }
};

function formatDate(date, format = 'date') {
    const lang = document.documentElement.lang || 'ar';
    const config = DATE_FORMATS[lang];
    const d = new Date(date);
    
    if (format === 'month') {
        return config.monthNames[d.getMonth()] + ' ' + d.getFullYear();
    }
    
    // Simple formatting for demo - use moment.js or date-fns in production
    const day = String(d.getDate()).padStart(2, '0');
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const year = d.getFullYear();
    
    return lang === 'ar' ? `${day}/${month}/${year}` : `${month}/${day}/${year}`;
}

// ==================== USER ANALYTICS FILTERING ====================
class AnalyticsFilter {
    constructor() {
        this.filters = {
            dateRange: null,
            userType: 'all',
            category: 'all',
            sortBy: 'date_desc'
        };
        
        this.init();
    }
    
    init() {
        // Date range picker
        this.initDateRangePicker();
        
        // Filter event listeners
        $('#filter-user-type, #filter-category, #filter-sort').on('change', () => this.applyFilters());
        
        // Export buttons
        $('#export-csv').on('click', () => this.exportData('csv'));
        $('#export-pdf').on('click', () => this.exportData('pdf'));
    }
    
    initDateRangePicker() {
        const lang = document.documentElement.lang || 'ar';
        const isRTL = lang === 'ar';
        
        $('#analytics-date-range').daterangepicker({
            locale: {
                format: 'DD/MM/YYYY',
                separator: ' - ',
                applyLabel: isRTL ? 'تطبيق' : 'Apply',
                cancelLabel: isRTL ? 'إلغاء' : 'Cancel',
                daysOfWeek: isRTL 
                    ? ['أح', 'اث', 'ثل', 'أر', 'خم', 'جم', 'سب']
                    : ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'],
                monthNames: isRTL 
                    ? DATE_FORMATS.ar.monthNames
                    : DATE_FORMATS.en.monthNames,
                firstDay: isRTL ? 6 : 0 // Saturday for Arabic, Sunday for English
            },
            opens: isRTL ? 'left' : 'right',
            drops: 'down',
            showDropdowns: true,
            autoApply: true,
            linkedCalendars: false,
            startDate: moment().subtract(30, 'days'),
            endDate: moment()
        }, (start, end) => {
            this.filters.dateRange = {
                start: start.format('YYYY-MM-DD'),
                end: end.format('YYYY-MM-DD')
            };
            this.applyFilters();
        });
    }
    
    applyFilters() {
        const filters = {
            ...this.filters,
            user_type: $('#filter-user-type').val(),
            category: $('#filter-category').val(),
            sort_by: $('#filter-sort').val()
        };
        
        showLoading();
        
        $.ajax({
            url: '/analytics/filter/',
            method: 'POST',
            data: filters,
            success: (response) => {
                this.updateAnalyticsDisplay(response);
                this.updateCharts(response.chart_data);
                hideLoading();
            },
            error: (xhr) => {
                console.error('Filter error:', xhr);
                hideLoading();
                showToast('error', 'Failed to apply filters');
            }
        });
    }
    
    updateAnalyticsDisplay(data) {
        // Update summary cards
        $('#total-users').text(data.summary.total_users.toLocaleString());
        $('#active-users').text(data.summary.active_users.toLocaleString());
        $('#total-orders').text(data.summary.total_orders.toLocaleString());
        $('#total-revenue').text(formatCurrencyArabic(data.summary.total_revenue));
        
        // Update table
        this.updateTable(data.users);
    }
    
    updateTable(users) {
        const tbody = $('#analytics-table tbody');
        tbody.empty();
        
        users.forEach(user => {
            const row = `
                <tr>
                    <td>${user.id}</td>
                    <td>${user.name}</td>
                    <td>${user.email}</td>
                    <td>${formatDate(user.join_date)}</td>
                    <td>${user.total_orders}</td>
                    <td>${formatCurrencyArabic(user.total_spent)}</td>
                    <td>
                        <span class="badge bg-${user.status === 'active' ? 'success' : 'warning'}">
                            ${user.status}
                        </span>
                    </td>
                    <td>
                        <button class="btn btn-sm btn-outline-primary view-details" 
                                data-user-id="${user.id}">
                            ${document.documentElement.lang === 'ar' ? 'تفاصيل' : 'Details'}
                        </button>
                    </td>
                </tr>
            `;
            tbody.append(row);
        });
        
        // Add event listeners to detail buttons
        $('.view-details').on('click', function() {
            const userId = $(this).data('user-id');
            showUserDetails(userId);
        });
    }
    
    updateCharts(chartData) {
        if (typeof Chart !== 'undefined') {
            // Update user growth chart
            this.updateUserGrowthChart(chartData.user_growth);
            
            // Update revenue chart
            this.updateRevenueChart(chartData.revenue);
        }
    }
    
    updateUserGrowthChart(data) {
        const ctx = document.getElementById('user-growth-chart');
        if (!ctx) return;
        
        const lang = document.documentElement.lang || 'ar';
        const isRTL = lang === 'ar';
        
        new Chart(ctx.getContext('2d'), {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: isRTL ? 'نمو المستخدمين' : 'User Growth',
                    data: data.values,
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: isRTL ? 'left' : 'top',
                        rtl: isRTL
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value.toLocaleString();
                            }
                        }
                    }
                }
            }
        });
    }
    
    updateRevenueChart(data) {
        const ctx = document.getElementById('revenue-chart');
        if (!ctx) return;
        
        const lang = document.documentElement.lang || 'ar';
        const isRTL = lang === 'ar';
        
        new Chart(ctx.getContext('2d'), {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: isRTL ? 'الإيرادات' : 'Revenue',
                    data: data.values,
                    backgroundColor: 'rgba(40, 167, 69, 0.7)',
                    borderColor: '#28a745',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: isRTL ? 'left' : 'top',
                        rtl: isRTL
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return formatCurrencyArabic(context.raw);
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        ticks: {
                            callback: function(value) {
                                return formatCurrencyArabic(value);
                            }
                        }
                    }
                }
            }
        });
    }
    
    exportData(format) {
        const params = new URLSearchParams({
            ...this.filters,
            format: format,
            _export: 'true'
        });
        
        window.open(`/analytics/export/?${params.toString()}`, '_blank');
    }
}

// ==================== CART FUNCTIONS ====================
function updateCartBadge() {
    const cached = CART_STORAGE.get();
    if (cached) {
        $('.cart-badge').text(cached.count || 0);
        return Promise.resolve(cached.count);
    }
    
    return $.getJSON('/orders/cart/count/')
        .then(response => {
            const count = response.count || 0;
            CART_STORAGE.set({ count });
            $('.cart-badge').text(count);
            return count;
        })
        .catch(() => {
            $('.cart-badge').text('0');
            return 0;
        });
}

function updateCartTotal() {
    let total = 0;
    
    $('.cart-subtotal').each(function() {
        const subtotal = parseCurrency($(this).text());
        total = Math.round((total + subtotal) * KUWAIT_CURRENCY.precision) / KUWAIT_CURRENCY.precision;
    });
    
    $('#cart-total').text(formatCurrencyArabic(total));
}

// ==================== TOAST NOTIFICATION ====================
function showToast(type, message, duration = 3000) {
    const lang = document.documentElement.lang || 'ar';
    const isRTL = lang === 'ar';
    
    // Create toast container if not exists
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
    
    // Create toast
    const toastId = 'toast-' + Date.now();
    const toast = document.createElement('div');
    toast.id = toastId;
    toast.className = `toast align-items-center text-bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="fas ${getToastIcon(type)} me-2"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" 
                    data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;
    
    container.appendChild(toast);
    
    // Initialize and show
    const bsToast = new bootstrap.Toast(toast, {
        animation: true,
        autohide: true,
        delay: duration
    });
    
    bsToast.show();
    
    // Remove after hide
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
    
    return toastId;
}

function getToastIcon(type) {
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    return icons[type] || 'fa-info-circle';
}

// ==================== INITIALIZATION ====================
$(document).ready(function() {
    // Update cart
    updateCartBadge();
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
    
    // Auto-dismiss alerts
    setTimeout(() => {
        $('.alert:not(.alert-permanent)').fadeTo(500, 0).slideUp(500, function() {
            $(this).remove();
        });
    }, 5000);
    
    // Initialize analytics filter if on analytics page
    if ($('#analytics-date-range').length) {
        window.analyticsFilter = new AnalyticsFilter();
    }
    
    // Cart quantity updates
    $('.cart-quantity').on('change', function() {
        const itemId = $(this).data('item-id');
        let quantity = Math.max(1, parseInt($(this).val()) || 1);
        const price = parseFloat($(this).data('price'));
        
        // Update subtotal
        const subtotal = (price * quantity).toFixed(KUWAIT_CURRENCY.decimals);
        $('#subtotal-' + itemId).text(formatCurrencyArabic(subtotal));
        
        // Update total and invalidate cache
        updateCartTotal();
        CART_STORAGE.clear();
    });
    
    // Add to cart buttons
    $('.add-to-cart-btn').on('click', function() {
        const productId = $(this).data('product-id');
        const productName = $(this).data('product-name');
        
        $.post(`/orders/cart/add/${productId}/`)
            .done(response => {
                if (response.success) {
                    CART_STORAGE.clear();
                    updateCartBadge().then(() => {
                        showToast('success', `${productName} added to cart!`);
                    });
                }
            })
            .fail(() => {
                showToast('error', 'Failed to add product to cart');
            });
    });
    
    // Sync cart across tabs
    CART_STORAGE.sync();
    
    // Initialize RTL charts
    if (typeof Chart !== 'undefined') {
        initializeRTLCharts();
    }
    
    // Performance monitoring
    if ('PerformanceObserver' in window) {
        const observer = new PerformanceObserver((list) => {
            list.getEntries().forEach(entry => {
                if (entry.duration > 1000) {
                    console.warn(`Slow operation detected: ${entry.name} took ${entry.duration.toFixed(2)}ms`);
                }
            });
        });
        observer.observe({ entryTypes: ['longtask'] });
    }
});

// ==================== RTL CHART CONFIGURATION ====================
function initializeRTLCharts() {
    const lang = document.documentElement.lang || 'ar';
    const isRTL = lang === 'ar';
    
    if (isRTL && typeof Chart !== 'undefined') {
        // Set Arabic font
        Chart.defaults.font.family = 'Cairo, Arial, sans-serif';
        
        // RTL configuration
        Chart.defaults.rtl = true;
        Chart.defaults.plugins.legend.position = 'left';
        Chart.defaults.plugins.legend.rtl = true;
        
        // Tooltip RTL alignment
        Chart.defaults.plugins.tooltip.titleAlign = 'right';
        Chart.defaults.plugins.tooltip.bodyAlign = 'right';
        Chart.defaults.plugins.tooltip.footerAlign = 'right';
        
        // Update existing charts
        Chart.instances.forEach(chart => {
            chart.options.rtl = true;
            chart.update();
        });
    }
}

// ==================== LOADING INDICATOR ====================
function showLoading(selector = 'body') {
    let spinner = $('#loading-spinner');
    if (spinner.length === 0) {
        const spinnerHtml = `
            <div id="loading-spinner" class="loading-overlay">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
            </div>
        `;
        $(selector).append(spinnerHtml);
    }
    $('#loading-spinner').removeClass('d-none');
}

function hideLoading() {
    $('#loading-spinner').addClass('d-none');
}

// ==================== USER DETAILS MODAL ====================
function showUserDetails(userId) {
    showLoading();
    
    $.get(`/analytics/user/${userId}/`)
        .done(data => {
            $('#user-details-modal .modal-body').html(`
                <div class="row">
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'المعلومات الأساسية' : 'Basic Info'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'الاسم:' : 'Name:'}</strong> ${data.name}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'البريد الإلكتروني:' : 'Email:'}</strong> ${data.email}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'تاريخ الانضمام:' : 'Join Date:'}</strong> ${formatDate(data.join_date)}</p>
                    </div>
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'الإحصائيات' : 'Statistics'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'عدد الطلبات:' : 'Total Orders:'}</strong> ${data.total_orders}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'إجمالي الإنفاق:' : 'Total Spent:'}</strong> ${formatCurrencyArabic(data.total_spent)}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'متوسط الطلب:' : 'Average Order:'}</strong> ${formatCurrencyArabic(data.avg_order)}</p>
                    </div>
                    <div class="col-md-4">
                        <h5>${document.documentElement.lang === 'ar' ? 'النشاط' : 'Activity'}</h5>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'الحالة:' : 'Status:'}</strong> 
                            <span class="badge bg-${data.status === 'active' ? 'success' : 'warning'}">${data.status}</span>
                        </p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'آخر زيارة:' : 'Last Visit:'}</strong> ${formatDate(data.last_visit)}</p>
                        <p><strong>${document.documentElement.lang === 'ar' ? 'آخر طلب:' : 'Last Order:'}</strong> ${formatDate(data.last_order)}</p>
                    </div>
                </div>
                ${data.recent_orders ? `
                <div class="mt-4">
                    <h5>${document.documentElement.lang === 'ar' ? 'الطلبات الأخيرة' : 'Recent Orders'}</h5>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead>
                                <tr>
                                    <th>${document.documentElement.lang === 'ar' ? 'رقم الطلب' : 'Order #'}</th>
                                    <th>${document.documentElement.lang === 'ar' ? 'التاريخ' : 'Date'}</th>
                                    <th>${document.documentElement.lang === 'ar' ? 'المبلغ' : 'Amount'}</th>
                                    <th>${document.documentElement.lang === 'ar' ? 'الحالة' : 'Status'}</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${data.recent_orders.map(order => `
                                    <tr>
                                        <td>#${order.id}</td>
                                        <td>${formatDate(order.date)}</td>
                                        <td>${formatCurrencyArabic(order.amount)}</td>
                                        <td><span class="badge bg-${order.status === 'completed' ? 'success' : 'warning'}">${order.status}</span></td>
                                    </tr>
                                `).join('')}
                            </tbody>
                        </table>
                    </div>
                </div>
                ` : ''}
            `);
            
            const modal = new bootstrap.Modal(document.getElementById('user-details-modal'));
            modal.show();
        })
        .fail(() => {
            showToast('error', 'Failed to load user details');
        })
        .always(() => {
            hideLoading();
        });
}

// Expose utility functions globally
window.formatCurrencyArabic = formatCurrencyArabic;
window.showToast = showToast;
window.showLoading = showLoading;
window.hideLoading = hideLoading;

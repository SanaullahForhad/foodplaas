// Foodplaas Main JavaScript

$(document).ready(function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Form validation
    $('form.needs-validation').on('submit', function(event) {
        if (!this.checkValidity()) {
            event.preventDefault();
            event.stopPropagation();
        }
        $(this).addClass('was-validated');
    });

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        $('.alert:not(.alert-permanent)').fadeTo(500, 0).slideUp(500, function(){
            $(this).remove();
        });
    }, 5000);

    // Cart quantity updates
    $('.cart-quantity').on('change', function() {
        var itemId = $(this).data('item-id');
        var quantity = $(this).val();
        var price = $(this).data('price');
        
        // Update subtotal
        var subtotal = price * quantity;
        $('#subtotal-' + itemId).text('KD ' + subtotal.toFixed(3));
        
        // Recalculate cart total
        updateCartTotal();
    });

    // Language switcher
    $('.language-switcher').on('click', function(e) {
        e.preventDefault();
        var lang = $(this).data('lang');
        
        $.ajax({
            url: '/set-language/',
            method: 'POST',
            data: {
                'language': lang,
                'csrfmiddlewaretoken': $('input[name="csrfmiddlewaretoken"]').val()
            },
            success: function(response) {
                if (response.success) {
                    location.reload();
                }
            }
        });
    });

    // Product image gallery
    $('.product-thumbnail').on('click', function() {
        var mainImage = $(this).data('image');
        $('.product-main-image').attr('src', mainImage);
        $('.product-thumbnail').removeClass('active');
        $(this).addClass('active');
    });

    // Rating stars
    $('.rating-stars i').on('click', function() {
        var rating = $(this).data('rating');
        $(this).parent().find('i').each(function(index) {
            if (index < rating) {
                $(this).removeClass('far').addClass('fas text-warning');
            } else {
                $(this).removeClass('fas text-warning').addClass('far');
            }
        });
        $('#rating-input').val(rating);
    });

    // Toggle RTL/LTR based on language
    function updateDirection() {
        var lang = $('html').attr('lang');
        if (lang === 'ar') {
            $('html').attr('dir', 'rtl');
            $('body').addClass('rtl');
        } else {
            $('html').attr('dir', 'ltr');
            $('body').removeClass('rtl');
        }
    }

    // Call on page load
    updateDirection();
});

// Cart total calculation
function updateCartTotal() {
    var total = 0;
    $('.cart-subtotal').each(function() {
        var subtotal = parseFloat($(this).text().replace('KD ', ''));
        if (!isNaN(subtotal)) {
            total += subtotal;
        }
    });
    $('#cart-total').text('KD ' + total.toFixed(3));
}

// Format currency
function formatCurrency(amount) {
    return 'KD ' + parseFloat(amount).toFixed(3);
}

// Show loading spinner
function showLoading() {
    $('#loading-spinner').removeClass('d-none');
}

// Hide loading spinner
function hideLoading() {
    $('#loading-spinner').addClass('d-none');
}

// Copy to clipboard
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        alert('Copied to clipboard!');
    }, function(err) {
        console.error('Could not copy text: ', err);
    });
}

// Mobile menu toggle
function toggleMobileMenu() {
    $('#mobile-menu').toggleClass('show');
}

// Initialize date pickers
function initDatePickers() {
    $('.datepicker').datepicker({
        format: 'yyyy-mm-dd',
        autoclose: true,
        todayHighlight: true
    });
}

// Search functionality
function performSearch(query) {
    if (query.length > 2) {
        $.ajax({
            url: '/products/search/',
            method: 'GET',
            data: {
                'q': query
            },
            success: function(response) {
                $('#search-results').html(response);
            }
        });
    }
}

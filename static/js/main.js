// TechShop Main JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize Hero Slideshow
    initHeroSlideshow();

    // Add to cart functionality
    document.querySelectorAll('.add-to-cart-btn').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const productId = this.dataset.productId;
            const quantity = document.querySelector('#quantity-' + productId)?.value || 1;
            const variantId = document.querySelector('#variant-' + productId)?.value || '';
            
            addToCart(productId, quantity, variantId);
        });
    });

    // Quantity buttons
    document.querySelectorAll('.quantity-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
            const input = this.parentElement.querySelector('input');
            const currentValue = parseInt(input.value);
            const action = this.dataset.action;
            
            if (action === 'increase') {
                input.value = currentValue + 1;
            } else if (action === 'decrease' && currentValue > 1) {
                input.value = currentValue - 1;
            }
            
            // Trigger change event for cart update
            input.dispatchEvent(new Event('change'));
        });
    });

    // Auto-dismiss alerts
    setTimeout(function() {
        document.querySelectorAll('.alert-dismissible').forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

// Add to cart AJAX
function addToCart(productId, quantity, variantId) {
    const btn = document.querySelector(`[data-product-id="${productId}"]`);
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span class="loading-spinner"></span> Ekleniyor...';
    btn.disabled = true;

    fetch(`/siparisler/sepet/ekle/${productId}/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: `quantity=${quantity}&variant_id=${variantId}`
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showToast('Başarılı', 'Ürün sepete eklendi!', 'success');
            updateCartCount(data.cart_count);
        } else {
            showToast('Hata', data.message || 'Bir hata oluştu', 'danger');
        }
    })
    .catch(error => {
        showToast('Hata', 'Bir hata oluştu', 'danger');
    })
    .finally(() => {
        btn.innerHTML = originalText;
        btn.disabled = false;
    });
}

// Update cart count in navbar
function updateCartCount(count) {
    const badge = document.querySelector('.nav-link .badge.rounded-pill');
    if (badge) {
        badge.textContent = count;
        if (count === 0) {
            badge.style.display = 'none';
        } else {
            badge.style.display = '';
        }
    }
}

// Show toast notification
function showToast(title, message, type) {
    const toastContainer = document.querySelector('.toast-container') || createToastContainer();
    
    const toastHTML = `
        <div class="toast" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="toast-header bg-${type} text-white">
                <strong class="me-auto">${title}</strong>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast"></button>
            </div>
            <div class="toast-body">
                ${message}
            </div>
        </div>
    `;
    
    toastContainer.insertAdjacentHTML('beforeend', toastHTML);
    const toastElement = toastContainer.lastElementChild;
    const toast = new bootstrap.Toast(toastElement, { autohide: true, delay: 3000 });
    toast.show();
    
    toastElement.addEventListener('hidden.bs.toast', function() {
        this.remove();
    });
}

function createToastContainer() {
    const container = document.createElement('div');
    container.className = 'toast-container';
    document.body.appendChild(container);
    return container;
}

// Get CSRF token from cookies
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

// Image gallery for product detail
function changeMainImage(src) {
    document.getElementById('main-product-image').src = src;
}

// Price filter
function updatePriceFilter(value, targetId) {
    document.getElementById(targetId).textContent = value + ' TL';
}

// Mark notification as read
function markNotificationRead(notificationId) {
    fetch(`/hesap/bildirim/${notificationId}/oku/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCookie('csrftoken')
        }
    });
}

// Confirm action
function confirmAction(message) {
    return confirm(message);
}

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('tr-TR', {
        style: 'currency',
        currency: 'TRY'
    }).format(amount);
}

// Countdown timer for payment deadline
function startPaymentCountdown(deadline) {
    const countdownElement = document.getElementById('payment-countdown');
    if (!countdownElement) return;

    const deadlineDate = new Date(deadline);
    
    const timer = setInterval(function() {
        const now = new Date();
        const diff = deadlineDate - now;
        
        if (diff <= 0) {
            clearInterval(timer);
            countdownElement.innerHTML = '<span class="text-danger">Süre doldu!</span>';
            // Reload page to show cancelled status
            setTimeout(() => location.reload(), 2000);
            return;
        }
        
        const minutes = Math.floor(diff / 60000);
        const seconds = Math.floor((diff % 60000) / 1000);
        
        countdownElement.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
        
        if (minutes < 5) {
            countdownElement.classList.add('text-danger');
        }
    }, 1000);
}

// ========== Hero Product Slideshow ==========
function initHeroSlideshow() {
    const slideshow = document.getElementById('heroSlideshow');
    if (!slideshow) return;

    const slides = slideshow.querySelectorAll('.slide');
    const indicators = slideshow.querySelectorAll('.indicator');
    
    if (slides.length <= 1) return;

    let currentIndex = 0;
    let interval;

    function goToSlide(index) {
        // Remove active from current slide
        slides[currentIndex].classList.remove('active');
        slides[currentIndex].classList.add('prev');
        indicators[currentIndex]?.classList.remove('active');

        // Update index
        currentIndex = index;
        if (currentIndex >= slides.length) currentIndex = 0;
        if (currentIndex < 0) currentIndex = slides.length - 1;

        // Remove prev class after transition
        setTimeout(() => {
            slides.forEach(slide => slide.classList.remove('prev'));
        }, 600);

        // Add active to new slide
        slides[currentIndex].classList.add('active');
        indicators[currentIndex]?.classList.add('active');
    }

    function nextSlide() {
        goToSlide(currentIndex + 1);
    }

    function startAutoplay() {
        interval = setInterval(nextSlide, 3000); // 3 saniye ara
    }

    function stopAutoplay() {
        clearInterval(interval);
    }

    // Click on indicators
    indicators.forEach((indicator, index) => {
        indicator.addEventListener('click', () => {
            stopAutoplay();
            goToSlide(index);
            startAutoplay();
        });
    });

    // Pause on hover
    slideshow.addEventListener('mouseenter', stopAutoplay);
    slideshow.addEventListener('mouseleave', startAutoplay);

    // Start autoplay
    startAutoplay();
}

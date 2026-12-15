const API_BASE = '/api/';

// Show/hide loading (using global functions from base.html)
window.showLoading = window.showLoading || function() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.remove('hidden');
        overlay.classList.add('flex');
    }
};

window.hideLoading = window.hideLoading || function() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.add('hidden');
        overlay.classList.remove('flex');
    }
};

window.showToast = window.showToast || function(message, type = 'success') {
    const toast = document.getElementById('toast');
    if (toast) {
        toast.textContent = message;
        toast.classList.remove('hidden');
        toast.style.backgroundColor = type === 'error' ? '#ef4444' : '#10b981';
        setTimeout(() => {
            toast.classList.add('hidden');
        }, 3000);
    }
};

// ========== ARTICLE FUNCTIONS ==========

// Load featured articles (most viewed in last 30 days)
async function loadFeaturedArticles() {
    const container = document.getElementById('featured-articles');
    if (!container) return;
    
    try {
        // Use the popular endpoint from your API
        const response = await fetch('/api/articles/api/articles/popular/?limit=3');
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const articles = await response.json();
        displayFeaturedArticles(articles);
    } catch (error) {
        console.error('Error loading featured articles:', error);
        // Fallback to regular list with ordering
        try {
            const fallbackResponse = await fetch('/api/articles/api/articles/?ordering=-view_count&limit=3');
            if (fallbackResponse.ok) {
                const articles = await fallbackResponse.json();
                displayFeaturedArticles(articles);
            } else {
                container.innerHTML = '<p class="text-gray-500">Unable to load featured articles.</p>';
            }
        } catch (fallbackError) {
            console.error('Fallback also failed:', fallbackError);
            container.innerHTML = '<p class="text-gray-500">Unable to load featured articles. Please try again later.</p>';
        }
    }
}

// Display featured articles
function displayFeaturedArticles(articles) {
    const container = document.getElementById('featured-articles');
    if (!container) return;
    
    if (!articles || articles.length === 0) {
        container.innerHTML = '<p class="text-gray-500">No featured articles available at this time.</p>';
        return;
    }
    
    container.innerHTML = articles.map(article => `
        <div class="bg-white rounded-lg shadow-md overflow-hidden hover:shadow-lg transition-shadow">
            ${article.featured_image ? `<img src="${article.featured_image}" alt="${escapeHtml(article.title)}" class="w-full h-48 object-cover" onerror="this.style.display='none'">` : ''}
            <div class="p-6">
                <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-semibold text-indigo-600 uppercase">${escapeHtml(article.category_names?.join(', ') || 'General')}</span>
                    <span class="text-xs text-gray-500">${article.view_count || 0} views</span>
                </div>
                <h3 class="text-xl font-bold mb-2">
                    <a href="/article/${article.slug}/" class="text-gray-800 hover:text-indigo-600">${escapeHtml(article.title)}</a>
                </h3>
                <p class="text-gray-600 mb-4">${escapeHtml(article.excerpt || 'Click to read more...')}</p>
                <div class="flex items-center justify-between">
                    <span class="text-sm text-gray-500">By ${escapeHtml(article.author_name || 'Staff')}</span>
                    <span class="px-2 py-1 text-xs rounded ${getTierBadgeClass(article.required_tier)}">${article.required_tier}</span>
                </div>
            </div>
        </div>
    `).join('');
}

// Load categories for popular topics
async function loadCategories() {
    const container = document.getElementById('popular-topics');
    if (!container) return;
    
    try {
        const response = await fetch('/api/articles/api/categories/');
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const categories = await response.json();
        displayCategories(categories);
    } catch (error) {
        console.error('Error loading categories:', error);
        container.innerHTML = '<p class="text-gray-500">Unable to load categories.</p>';
    }
}

// Display categories
function displayCategories(categories) {
    const container = document.getElementById('popular-topics');
    if (!container) return;
    
    if (!categories || categories.length === 0) {
        container.innerHTML = '<p class="text-gray-500">No categories available.</p>';
        return;
    }
    
    container.innerHTML = categories.map(category => `
        <a href="/category/${category.slug}/" class="inline-block bg-gray-100 rounded-full px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-indigo-100 hover:text-indigo-700 transition-colors">
            ${escapeHtml(category.name)}
        </a>
    `).join('');
}

// Helper: Get tier badge CSS class
function getTierBadgeClass(tier) {
    switch(tier) {
        case 'free':
            return 'bg-green-100 text-green-800';
        case 'premium':
            return 'bg-yellow-100 text-yellow-800';
        case 'pro':
            return 'bg-purple-100 text-purple-800';
        default:
            return 'bg-gray-100 text-gray-800';
    }
}

// Helper: Escape HTML to prevent XSS
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ========== SUBSCRIPTION FUNCTIONS ==========

// Fetch user subscription status
async function fetchUserSubscription() {
    const token = localStorage.getItem('access_token');
    if (!token) return null;
    
    try {
        const response = await fetch(`${API_BASE}payments/current-subscription/`, {
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            updateSubscriptionUI(data);
            return data;
        }
    } catch (error) {
        console.error('Error fetching subscription:', error);
    }
    return null;
}

// Update UI based on subscription status
function updateSubscriptionUI(subscription) {
    const subscribeButtons = document.querySelectorAll('.subscribe-btn');
    const subscriptionBadge = document.getElementById('subscriptionBadge');
    
    if (subscription && subscription.has_active_subscription && subscription.subscription) {
        const subData = subscription.subscription;
        const planId = subData.plan_details?.id;
        
        subscribeButtons.forEach(btn => {
            if (btn.dataset.planId && parseInt(btn.dataset.planId) === planId) {
                btn.textContent = 'Current Plan';
                btn.disabled = true;
                btn.classList.remove('btn-gradient', 'bg-gray-200', 'hover:bg-gray-300');
                btn.classList.add('bg-green-500', 'text-white', 'cursor-not-allowed', 'opacity-70');
            }
        });
        
        if (subscriptionBadge) {
            subscriptionBadge.textContent = subData.plan_details?.name || '';
            subscriptionBadge.classList.remove('hidden');
        }
    }
}

// Handle checkout
async function handleCheckout(planId, variantId) {
    const token = localStorage.getItem('access_token');
    if (!token) {
        window.location.href = '/login/';
        return;
    }
    
    showLoading();
    try {
        const response = await fetch(`${API_BASE}payments/create-checkout/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({ variant_id: variantId || planId })
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.checkout_url) {
                window.location.href = data.checkout_url;
            }
        } else {
            const error = await response.json();
            showToast(error.error || 'Checkout failed', 'error');
            hideLoading();
        }
    } catch (error) {
        showToast('Network error. Please try again.', 'error');
        hideLoading();
    }
}

// Format currency
function formatCurrency(amount, currency = 'USD') {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: currency
    }).format(amount);
}

// Format date
function formatDate(dateString) {
    return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
}

// Get CSRF token from cookies (for non-JWT endpoints if needed)
function getCsrfToken() {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, 10) === ('csrftoken' + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(10));
                break;
            }
        }
    }
    return cookieValue;
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Load articles and categories
    loadFeaturedArticles();
    loadCategories();
    
    // Fetch subscription status if user is logged in
    const hasToken = localStorage.getItem('access_token');
    if (hasToken) {
        fetchUserSubscription();
    }
    
    // Add smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({ behavior: 'smooth' });
            }
        });
    });
});
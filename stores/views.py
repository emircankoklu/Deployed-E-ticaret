from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Sum, Count, Q
from django.utils import timezone

from .models import Store
from products.models import Product
from orders.models import OrderItem


def store_list(request):
    """List all active stores"""
    stores = Store.objects.filter(status=Store.Status.ACTIVE)
    
    paginator = Paginator(stores, 12)
    page = request.GET.get('page')
    stores = paginator.get_page(page)
    
    return render(request, 'stores/list.html', {'stores': stores})


def store_detail(request, slug):
    """Store detail page"""
    store = get_object_or_404(Store, slug=slug)
    products = Product.objects.filter(store=store, status=Product.Status.ACTIVE)
    
    # Sorting
    sort = request.GET.get('sort', 'newest')
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'rating':
        products = products.order_by('-rating')
    else:
        products = products.order_by('-created_at')
    
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    return render(request, 'stores/detail.html', {
        'store': store,
        'products': products,
    })


# ============ SELLER VIEWS ============

def seller_required(view_func):
    """Decorator for seller-only views"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_seller:
            messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
            return redirect('core:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@seller_required
def seller_dashboard(request):
    """Seller main dashboard"""
    store = request.user.store
    
    # Stats
    total_products = store.products.count()
    active_products = store.products.filter(status=Product.Status.ACTIVE).count()
    
    # Orders stats
    this_month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_orders = OrderItem.objects.filter(
        product__store=store,
        order__created_at__gte=this_month
    ).count()
    
    monthly_revenue = OrderItem.objects.filter(
        product__store=store,
        order__created_at__gte=this_month,
        order__status__in=['paid', 'completed', 'delivered']
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Recent orders
    recent_orders = OrderItem.objects.filter(
        product__store=store
    ).select_related('order', 'product').order_by('-order__created_at')[:10]
    
    context = {
        'store': store,
        'total_products': total_products,
        'active_products': active_products,
        'monthly_orders': monthly_orders,
        'monthly_revenue': monthly_revenue,
        'recent_orders': recent_orders,
    }
    return render(request, 'stores/seller_dashboard.html', context)


@login_required
@seller_required
def store_profile(request):
    """Seller store profile"""
    store = request.user.store
    
    # Stats
    total_products = store.products.count()
    active_products = store.products.filter(status=Product.Status.ACTIVE).count()
    
    # Orders this month
    this_month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_orders = OrderItem.objects.filter(
        product__store=store,
        order__created_at__gte=this_month
    ).count()
    
    monthly_revenue = OrderItem.objects.filter(
        product__store=store,
        order__created_at__gte=this_month,
        order__status__in=['paid', 'completed', 'delivered']
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    context = {
        'store': store,
        'total_products': total_products,
        'active_products': active_products,
        'monthly_orders': monthly_orders,
        'monthly_revenue': monthly_revenue,
    }
    return render(request, 'stores/seller/profile.html', context)


@login_required
@seller_required
def store_edit(request):
    """Edit store profile"""
    from .forms import StoreForm
    
    store = request.user.store
    
    if request.method == 'POST':
        form = StoreForm(request.POST, request.FILES, instance=store)
        if form.is_valid():
            form.save()
            messages.success(request, 'Mağaza bilgileri güncellendi.')
            return redirect('stores:profile')
    else:
        form = StoreForm(instance=store)
    
    return render(request, 'stores/seller/edit.html', {'form': form, 'store': store})


@login_required
@seller_required
def store_stats(request):
    """Store statistics"""
    store = request.user.store
    
    # Date range
    period = request.GET.get('period', '30')
    days = int(period)
    start_date = timezone.now() - timezone.timedelta(days=days)
    
    # Sales stats
    order_items = OrderItem.objects.filter(
        product__store=store,
        order__created_at__gte=start_date
    )
    
    total_orders = order_items.count()
    total_revenue = order_items.filter(
        order__status__in=['paid', 'completed', 'delivered']
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Top products
    top_products = Product.objects.filter(store=store).annotate(
        sold=Sum('orderitem__quantity', filter=Q(orderitem__order__created_at__gte=start_date))
    ).order_by('-sold')[:10]
    
    # Return stats
    from orders.models import ReturnRequest
    return_count = ReturnRequest.objects.filter(
        order_item__product__store=store,
        created_at__gte=start_date
    ).count()
    
    context = {
        'store': store,
        'period': period,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'top_products': top_products,
        'return_count': return_count,
    }
    return render(request, 'stores/seller/stats.html', context)

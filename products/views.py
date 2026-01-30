from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse

from .models import Product, Category, Campaign, Coupon
from stores.models import Store


def product_list(request):
    """List all products with filtering"""
    products = Product.objects.filter(status=Product.Status.ACTIVE).select_related('store', 'category')
    categories = Category.objects.filter(is_active=True)
    
    # Filters
    category_slug = request.GET.get('category')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    sort = request.GET.get('sort', 'newest')
    discount = request.GET.get('discount')
    featured = request.GET.get('featured')
    search = request.GET.get('q')
    
    if category_slug:
        products = products.filter(category__slug=category_slug)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if discount:
        products = products.filter(discount_price__isnull=False)
    if featured:
        products = products.filter(is_featured=True)
    if search:
        products = products.filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )
    
    # Sorting
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'rating':
        products = products.order_by('-rating')
    elif sort == 'newest':
        products = products.order_by('-created_at')
    
    paginator = Paginator(products, 16)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    context = {
        'products': products,
        'categories': categories,
        'current_category': category_slug,
    }
    return render(request, 'products/product_list.html', context)


def category_products(request, slug):
    """Products in a category"""
    category = get_object_or_404(Category, slug=slug)
    products = Product.objects.filter(
        status=Product.Status.ACTIVE,
        category=category
    ).select_related('store')
    
    paginator = Paginator(products, 16)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    return render(request, 'products/category.html', {
        'category': category,
        'products': products,
    })


def product_search(request):
    """Search products"""
    query = request.GET.get('q', '')
    products = Product.objects.filter(status=Product.Status.ACTIVE)
    
    if query:
        products = products.filter(
            Q(name__icontains=query) | 
            Q(description__icontains=query) |
            Q(store__name__icontains=query)
        )
    
    paginator = Paginator(products, 16)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    return render(request, 'products/search.html', {
        'query': query,
        'products': products,
    })


def product_detail(request, slug):
    """Product detail page"""
    product = get_object_or_404(
        Product.objects.select_related('store', 'category'),
        slug=slug
    )
    
    # Get variants
    variants = product.variants.all()
    
    # Get images
    images = product.images.all()
    
    # Get reviews
    from reviews.models import Review
    reviews = Review.objects.filter(product=product, is_approved=True).select_related('user')[:10]
    
    # Related products
    related = Product.objects.filter(
        category=product.category,
        status=Product.Status.ACTIVE
    ).exclude(pk=product.pk)[:4]
    
    # Bundle items if bundle
    bundle_items = []
    if product.is_bundle:
        bundle_items = product.bundle_items.select_related('product')
    
    # Check if favorited
    is_favorite = False
    if request.user.is_authenticated:
        from .models import Favorite
        is_favorite = Favorite.objects.filter(user=request.user, product=product).exists()
    
    context = {
        'product': product,
        'variants': variants,
        'images': images,
        'reviews': reviews,
        'related': related,
        'bundle_items': bundle_items,
        'is_favorite': is_favorite,
    }
    return render(request, 'products/product_detail.html', context)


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
def seller_product_list(request):
    """List seller's products"""
    store = request.user.store
    products = Product.objects.filter(store=store)
    
    status_filter = request.GET.get('status')
    if status_filter:
        products = products.filter(status=status_filter)
    
    paginator = Paginator(products, 20)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    return render(request, 'products/seller/list.html', {'products': products})


@login_required
@seller_required
def seller_product_create(request):
    """Create new product"""
    from .forms import ProductForm
    
    store = request.user.store
    
    # Check if store can add products
    if not store.is_active:
        messages.error(request, 'Mağazanız aktif değil, ürün ekleyemezsiniz.')
        return redirect('products:seller_products')
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.store = store
            product.save()
            form.save_m2m()
            
            # Handle images
            images = request.FILES.getlist('images')
            from .models import ProductImage
            for i, img in enumerate(images):
                ProductImage.objects.create(
                    product=product,
                    image=img,
                    is_main=(i == 0),
                    order=i
                )
            
            messages.success(request, 'Ürün eklendi.')
            return redirect('products:seller_products')
    else:
        form = ProductForm()
    
    return render(request, 'products/seller/form.html', {'form': form, 'action': 'Ekle'})


@login_required
@seller_required
def seller_product_edit(request, pk):
    """Edit product"""
    from .forms import ProductForm
    
    product = get_object_or_404(Product, pk=pk, store=request.user.store)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ürün güncellendi.')
            return redirect('products:seller_products')
    else:
        form = ProductForm(instance=product)
    
    return render(request, 'products/seller/form.html', {
        'form': form,
        'product': product,
        'action': 'Düzenle'
    })


@login_required
@seller_required
def seller_product_delete(request, pk):
    """Delete product"""
    product = get_object_or_404(Product, pk=pk, store=request.user.store)
    
    if request.method == 'POST':
        product.status = Product.Status.INACTIVE
        product.save()
        messages.success(request, 'Ürün silindi.')
    
    return redirect('products:seller_products')


@login_required
@seller_required
def campaign_list(request):
    """List seller campaigns"""
    store = request.user.store
    campaigns = Campaign.objects.filter(store=store)
    
    return render(request, 'products/seller/campaigns.html', {'campaigns': campaigns})


@login_required
@seller_required
def campaign_create(request):
    """Create campaign"""
    from .forms import CampaignForm
    
    store = request.user.store
    
    if not store.can_create_campaigns:
        messages.error(request, 'Şu anda kampanya oluşturamazsınız.')
        return redirect('products:seller_campaigns')
    
    if request.method == 'POST':
        form = CampaignForm(request.POST, store=store)
        if form.is_valid():
            campaign = form.save(commit=False)
            campaign.store = store
            campaign.save()
            form.save_m2m()
            
            # Update product discount prices
            for product in campaign.products.all():
                if campaign.discount_type == 'percent':
                    product.discount_price = product.price * (1 - campaign.discount_value / 100)
                else:
                    product.discount_price = product.price - campaign.discount_value
                product.save()
            
            messages.success(request, 'Kampanya oluşturuldu.')
            return redirect('products:seller_campaigns')
    else:
        form = CampaignForm(store=store)
    
    return render(request, 'products/seller/campaign_form.html', {'form': form})


@login_required
@seller_required
def campaign_edit(request, pk):
    """Edit campaign"""
    from .forms import CampaignForm
    
    campaign = get_object_or_404(Campaign, pk=pk, store=request.user.store)
    
    if request.method == 'POST':
        form = CampaignForm(request.POST, instance=campaign, store=request.user.store)
        if form.is_valid():
            form.save()
            messages.success(request, 'Kampanya güncellendi.')
            return redirect('products:seller_campaigns')
    else:
        form = CampaignForm(instance=campaign, store=request.user.store)
    
    return render(request, 'products/seller/campaign_form.html', {
        'form': form,
        'campaign': campaign
    })


@login_required
@seller_required
def campaign_delete(request, pk):
    """Delete campaign"""
    campaign = get_object_or_404(Campaign, pk=pk, store=request.user.store)
    campaign.delete()
    messages.success(request, 'Kampanya silindi.')
    return redirect('products:seller_campaigns')


# ============ FAVORITES ============

@login_required
def favorites_list(request):
    """List user favorites"""
    from .models import Favorite
    favorites = Favorite.objects.filter(user=request.user).select_related('product', 'product__store')
    return render(request, 'products/favorites.html', {'favorites': favorites})


@login_required
def favorite_add(request, product_id):
    """Add product to favorites"""
    from .models import Favorite
    product = get_object_or_404(Product, pk=product_id)
    
    favorite, created = Favorite.objects.get_or_create(user=request.user, product=product)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'added': created})
    
    if created:
        messages.success(request, 'Ürün favorilere eklendi.')
    else:
        messages.info(request, 'Ürün zaten favorilerinizde.')
    
    return redirect('products:product_detail', slug=product.slug)


@login_required
def favorite_remove(request, product_id):
    """Remove product from favorites"""
    from .models import Favorite
    Favorite.objects.filter(user=request.user, product_id=product_id).delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Ürün favorilerden çıkarıldı.')
    return redirect('products:favorites')


# ============ PRODUCT REPORT ============

@login_required
def product_report(request, slug):
    """Report/complain about a product"""
    from .models import ProductReport
    from accounts.models import Notification, User
    
    product = get_object_or_404(Product, slug=slug)
    
    # Check if already reported
    existing = ProductReport.objects.filter(
        product=product, 
        reporter=request.user,
        status=ProductReport.Status.PENDING
    ).exists()
    
    if existing:
        messages.warning(request, 'Bu ürün için zaten bekleyen bir şikayetiniz var.')
        return redirect('products:product_detail', slug=slug)
    
    if request.method == 'POST':
        reason = request.POST.get('reason')
        description = request.POST.get('description')
        
        if reason and description:
            report = ProductReport.objects.create(
                product=product,
                reporter=request.user,
                reason=reason,
                description=description
            )
            
            # Notify admins
            admins = User.objects.filter(role=User.Role.ADMIN)
            for admin in admins:
                Notification.objects.create(
                    user=admin,
                    notification_type=Notification.Type.WARNING,
                    title='Yeni Ürün Şikayeti',
                    message=f'{product.name} ürünü şikayet edildi.',
                    link=f'/admin/sikayet/{report.pk}/'
                )
            
            messages.success(request, 'Şikayetiniz alındı. En kısa sürede incelenecektir.')
            return redirect('products:product_detail', slug=slug)
    
    return render(request, 'products/product_report.html', {
        'product': product,
        'reasons': ProductReport.Reason.choices,
    })

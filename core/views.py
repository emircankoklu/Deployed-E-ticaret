from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from django.core.paginator import Paginator

from accounts.models import User, SellerApplication, Notification
from products.models import Product, Category, Coupon, Campaign
from stores.models import Store
from orders.models import Order, OrderItem, ReturnRequest, Dispute


def home(request):
    """Homepage with featured products and categories"""
    categories = Category.objects.filter(is_active=True, parent__isnull=True)[:6]
    
    # Featured products
    featured_products = Product.objects.filter(
        status=Product.Status.ACTIVE,
        is_featured=True
    ).select_related('store', 'category').prefetch_related('images')[:8]
    
    # Discounted products (for rainbow section)
    discounted_products = Product.objects.filter(
        status=Product.Status.ACTIVE,
        discount_price__isnull=False,
        discount_price__lt=F('price')
    ).select_related('store', 'category').prefetch_related('images')[:8]
    
    # New arrivals
    new_products = Product.objects.filter(
        status=Product.Status.ACTIVE
    ).order_by('-created_at').select_related('store', 'category').prefetch_related('images')[:8]
    
    # Top rated products
    top_rated = Product.objects.filter(
        status=Product.Status.ACTIVE,
        rating__gte=4
    ).order_by('-rating').select_related('store', 'category').prefetch_related('images')[:4]
    
    context = {
        'categories': categories,
        'featured_products': featured_products,
        'discounted_products': discounted_products,
        'new_products': new_products,
        'top_rated': top_rated,
    }
    return render(request, 'core/home.html', context)


# ============ STATIC PAGES ============

def about(request):
    """About us page"""
    return render(request, 'core/about.html')


def terms(request):
    """Terms of service page"""
    return render(request, 'core/terms.html')


def privacy(request):
    """Privacy policy page"""
    return render(request, 'core/privacy.html')


def contact(request):
    """Contact page"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        # In production, send email here
        messages.success(request, 'Mesajınız alındı. En kısa sürede dönüş yapacağız.')
        return redirect('core:contact')
    return render(request, 'core/contact.html')


def order_tracking(request):
    """Order tracking page"""
    order = None
    query = request.GET.get('q', '')
    if query:
        order = Order.objects.filter(
            Q(order_number__iexact=query) | Q(tracking_code__iexact=query)
        ).first()
        if not order:
            messages.error(request, 'Sipariş bulunamadı. Lütfen kodu kontrol edin.')
    return render(request, 'core/order_tracking.html', {'order': order, 'query': query})


# ============ ADMIN VIEWS ============

def admin_required(view_func):
    """Decorator for admin-only views"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_admin:
            messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
            return redirect('core:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@admin_required
def admin_dashboard(request):
    """Admin dashboard with stats"""
    today = timezone.now().date()
    thirty_days_ago = today - timezone.timedelta(days=30)
    
    # Stats
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(
        status__in=['paid', 'completed', 'delivered']
    ).aggregate(Sum('total'))['total__sum'] or 0
    
    pending_applications = SellerApplication.objects.filter(
        status=SellerApplication.Status.PENDING
    ).count()
    
    open_disputes = Dispute.objects.filter(
        status__in=[Dispute.Status.OPEN, Dispute.Status.UNDER_REVIEW]
    ).count()
    
    # Recent orders
    recent_orders = Order.objects.order_by('-created_at')[:10]
    
    # Top sellers this month
    top_sellers = Store.objects.annotate(
        monthly_sales=Sum(
            'products__orderitem__total_price',
            filter=Q(products__orderitem__order__created_at__gte=thirty_days_ago)
        )
    ).order_by('-monthly_sales')[:5]
    
    # Most returned products
    most_returned = Product.objects.order_by('-return_count')[:5]
    
    # Risky users
    risky_users = User.objects.filter(is_risky=True).count()
    risky_sellers = Store.objects.filter(is_risky=True).count()
    
    context = {
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'pending_applications': pending_applications,
        'open_disputes': open_disputes,
        'recent_orders': recent_orders,
        'top_sellers': top_sellers,
        'most_returned': most_returned,
        'risky_users': risky_users,
        'risky_sellers': risky_sellers,
    }
    return render(request, 'core/admin/dashboard.html', context)


@login_required
@admin_required
def admin_sellers(request):
    """List all sellers"""
    status_filter = request.GET.get('status', '')
    search = request.GET.get('search', '')
    
    stores = Store.objects.all()
    
    if status_filter:
        stores = stores.filter(status=status_filter)
    if search:
        stores = stores.filter(
            Q(name__icontains=search) | Q(owner__username__icontains=search)
        )
    
    paginator = Paginator(stores, 20)
    page = request.GET.get('page')
    stores = paginator.get_page(page)
    
    return render(request, 'core/admin/sellers.html', {'stores': stores})


@login_required
@admin_required
def admin_seller_detail(request, pk):
    """Seller detail for admin"""
    store = get_object_or_404(Store, pk=pk)
    
    # Get seller stats
    total_products = store.products.count()
    total_orders = OrderItem.objects.filter(product__store=store).count()
    total_revenue = OrderItem.objects.filter(
        product__store=store,
        order__status__in=['paid', 'completed', 'delivered']
    ).aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    # Recent disputes
    disputes = Dispute.objects.filter(
        order_item__product__store=store
    ).order_by('-created_at')[:5]
    
    context = {
        'store': store,
        'total_products': total_products,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'disputes': disputes,
    }
    return render(request, 'core/admin/seller_detail.html', context)


@login_required
@admin_required
def admin_suspend_seller(request, pk):
    """Suspend a seller"""
    store = get_object_or_404(Store, pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        store.suspend(reason)
        
        # Notify seller
        Notification.objects.create(
            user=store.owner,
            notification_type=Notification.Type.WARNING,
            title='Mağazanız Askıya Alındı',
            message=f'Sebebi: {reason}',
            link='/magaza/yonetim/profil/'
        )
        
        messages.success(request, f'{store.name} askıya alındı.')
    
    return redirect('core:admin_seller_detail', pk=pk)


@login_required
@admin_required
def admin_activate_seller(request, pk):
    """Activate a suspended seller"""
    store = get_object_or_404(Store, pk=pk)
    store.activate()
    
    # Notify seller
    Notification.objects.create(
        user=store.owner,
        notification_type=Notification.Type.SUCCESS,
        title='Mağazanız Aktifleştirildi',
        message='Mağazanız tekrar aktif durumda.',
        link='/magaza/yonetim/profil/'
    )
    
    messages.success(request, f'{store.name} aktifleştirildi.')
    return redirect('core:admin_seller_detail', pk=pk)


@login_required
@admin_required
def admin_applications(request):
    """List seller applications"""
    status_filter = request.GET.get('status', 'pending')
    
    applications = SellerApplication.objects.all()
    if status_filter:
        applications = applications.filter(status=status_filter)
    
    paginator = Paginator(applications, 20)
    page = request.GET.get('page')
    applications = paginator.get_page(page)
    
    return render(request, 'core/admin/applications.html', {'applications': applications})


@login_required
@admin_required
def admin_application_detail(request, pk):
    """View and process seller application"""
    application = get_object_or_404(SellerApplication, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        note = request.POST.get('note', '')
        
        if action == 'approve':
            application.approve(request.user, note)
            messages.success(request, 'Başvuru onaylandı, satıcı hesabı oluşturuldu.')
        elif action == 'reject':
            application.reject(request.user, note)
            messages.info(request, 'Başvuru reddedildi.')
        
        return redirect('core:admin_applications')
    
    return render(request, 'core/admin/application_detail.html', {'application': application})


@login_required
@admin_required
def admin_disputes(request):
    """List disputes"""
    status_filter = request.GET.get('status', '')
    
    disputes = Dispute.objects.all()
    if status_filter:
        disputes = disputes.filter(status=status_filter)
    else:
        disputes = disputes.filter(status__in=[Dispute.Status.OPEN, Dispute.Status.UNDER_REVIEW])
    
    disputes = disputes.order_by('-created_at')
    
    paginator = Paginator(disputes, 20)
    page = request.GET.get('page')
    disputes = paginator.get_page(page)
    
    return render(request, 'core/admin/disputes.html', {'disputes': disputes})


@login_required
@admin_required
def admin_dispute_detail(request, pk):
    """View and resolve dispute"""
    dispute = get_object_or_404(Dispute, pk=pk)
    
    if request.method == 'POST':
        decision = request.POST.get('decision')
        notes = request.POST.get('notes', '')
        
        if decision in [Dispute.Status.RESOLVED_BUYER, Dispute.Status.RESOLVED_SELLER, Dispute.Status.CLOSED]:
            dispute.resolve(request.user, decision, notes)
            
            # Notify parties
            if dispute.order_item:
                Notification.objects.create(
                    user=dispute.order_item.order.buyer,
                    notification_type=Notification.Type.INFO,
                    title='Anlaşmazlık Çözüldü',
                    message=f'Karar: {dispute.get_status_display()}',
                )
                Notification.objects.create(
                    user=dispute.order_item.product.store.owner,
                    notification_type=Notification.Type.INFO,
                    title='Anlaşmazlık Çözüldü',
                    message=f'Karar: {dispute.get_status_display()}',
                )
            
            messages.success(request, 'Anlaşmazlık çözüldü.')
            return redirect('core:admin_disputes')
    
    # Get related messages if conversation exists
    conversation = None
    if dispute.order_item:
        from messaging.models import Conversation
        conversation = Conversation.objects.filter(
            order=dispute.order_item.order,
            buyer=dispute.order_item.order.buyer,
            seller=dispute.order_item.product.store.owner
        ).first()
    
    context = {
        'dispute': dispute,
        'conversation': conversation,
    }
    return render(request, 'core/admin/dispute_detail.html', context)


@login_required
@admin_required
def admin_reports(request):
    """Admin reports"""
    report_type = request.GET.get('type', 'sales')
    period = request.GET.get('period', '30')
    
    days = int(period)
    start_date = timezone.now() - timezone.timedelta(days=days)
    
    context = {'report_type': report_type, 'period': period}
    
    if report_type == 'sales':
        # Top selling products
        top_products = Product.objects.annotate(
            total_sold=Sum('orderitem__quantity', filter=Q(orderitem__order__created_at__gte=start_date))
        ).order_by('-total_sold')[:20]
        context['top_products'] = top_products
        
        # Top sellers
        top_sellers = Store.objects.annotate(
            total_revenue=Sum('products__orderitem__total_price', filter=Q(products__orderitem__order__created_at__gte=start_date))
        ).order_by('-total_revenue')[:20]
        context['top_sellers'] = top_sellers
        
    elif report_type == 'returns':
        # Most returned products
        most_returned = Product.objects.filter(
            return_count__gt=0
        ).order_by('-return_count')[:20]
        context['most_returned'] = most_returned
        
        # Return reasons
        return_reasons = ReturnRequest.objects.filter(
            created_at__gte=start_date
        ).values('reason').annotate(count=Count('id')).order_by('-count')
        context['return_reasons'] = return_reasons
        
    elif report_type == 'complaints':
        # Most complained sellers
        complained_sellers = Store.objects.annotate(
            dispute_count=Count('products__orderitem__disputes', filter=Q(products__orderitem__disputes__created_at__gte=start_date))
        ).filter(dispute_count__gt=0).order_by('-dispute_count')[:20]
        context['complained_sellers'] = complained_sellers
    
    return render(request, 'core/admin/reports.html', context)


@login_required
@admin_required
def admin_coupons(request):
    """List coupons"""
    coupons = Coupon.objects.all().order_by('-created_at')
    
    paginator = Paginator(coupons, 20)
    page = request.GET.get('page')
    coupons = paginator.get_page(page)
    
    return render(request, 'core/admin/coupons.html', {'coupons': coupons})


@login_required
@admin_required
def admin_coupon_create(request):
    """Create new coupon"""
    if request.method == 'POST':
        from products.forms import CouponForm
        form = CouponForm(request.POST)
        if form.is_valid():
            coupon = form.save(commit=False)
            coupon.created_by = request.user
            coupon.save()
            form.save_m2m()
            messages.success(request, 'Kupon oluşturuldu.')
            return redirect('core:admin_coupons')
    else:
        form = CouponForm()
    
    return render(request, 'core/admin/coupon_form.html', {'form': form})


@login_required
@admin_required
def admin_categories(request):
    """Manage categories"""
    categories = Category.objects.all().order_by('order', 'name')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create':
            name = request.POST.get('name')
            slug = request.POST.get('slug')
            parent_id = request.POST.get('parent')
            
            parent = Category.objects.get(pk=parent_id) if parent_id else None
            Category.objects.create(name=name, slug=slug, parent=parent)
            messages.success(request, 'Kategori oluşturuldu.')
        
        elif action == 'delete':
            category_id = request.POST.get('category_id')
            Category.objects.filter(pk=category_id).delete()
            messages.success(request, 'Kategori silindi.')
    
    return render(request, 'core/admin/categories.html', {'categories': categories})


@login_required
@admin_required
def admin_reviews(request):
    """Moderate reviews"""
    from reviews.models import Review, ReviewReport
    
    # Reported reviews
    reports = ReviewReport.objects.filter(status='pending').order_by('-created_at')
    
    if request.method == 'POST':
        review_id = request.POST.get('review_id')
        action = request.POST.get('action')
        reason = request.POST.get('reason', '')
        
        review = get_object_or_404(Review, pk=review_id)
        
        if action == 'reject':
            review.reject(request.user, reason)
            messages.success(request, 'Yorum kaldırıldı.')
        elif action == 'approve':
            review.is_approved = True
            review.approval_status = 'approved'
            review.save()
            messages.success(request, 'Yorum onaylandı.')
        
        # Update related reports
        ReviewReport.objects.filter(review=review, status='pending').update(
            status='reviewed' if action == 'approve' else 'action_taken',
            handled_by=request.user,
            handled_at=timezone.now()
        )
    
    paginator = Paginator(reports, 20)
    page = request.GET.get('page')
    reports = paginator.get_page(page)
    
    return render(request, 'core/admin/reviews.html', {'reports': reports})


@login_required
@admin_required
def admin_risky_users(request):
    """View risky users and sellers"""
    risky_buyers = User.objects.filter(is_risky=True, role=User.Role.BUYER)
    risky_sellers = Store.objects.filter(is_risky=True)
    
    # Auto-detect risky buyers (more than 5 returns in 30 days)
    thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
    frequent_returners = User.objects.annotate(
        return_count=Count(
            'orders__items__return_requests',
            filter=Q(orders__items__return_requests__created_at__gte=thirty_days_ago)
        )
    ).filter(return_count__gte=5, is_risky=False)
    
    # Auto-detect risky sellers (high late shipment ratio)
    late_sellers = Store.objects.filter(
        late_shipment_count__gte=10,
        is_risky=False
    )
    
    if request.method == 'POST':
        action = request.POST.get('action')
        user_id = request.POST.get('user_id')
        store_id = request.POST.get('store_id')
        reason = request.POST.get('reason', '')
        
        if action == 'mark_risky_user' and user_id:
            user = User.objects.get(pk=user_id)
            user.is_risky = True
            user.risk_reason = reason
            user.risk_marked_at = timezone.now()
            user.save()
            messages.success(request, f'{user.username} riskli olarak işaretlendi.')
        
        elif action == 'mark_risky_seller' and store_id:
            store = Store.objects.get(pk=store_id)
            store.is_risky = True
            store.risk_reason = reason
            store.save()
            messages.success(request, f'{store.name} riskli olarak işaretlendi.')
        
        elif action == 'clear_risk_user' and user_id:
            user = User.objects.get(pk=user_id)
            user.is_risky = False
            user.risk_reason = ''
            user.save()
            messages.success(request, f'{user.username} risk işareti kaldırıldı.')
        
        elif action == 'clear_risk_seller' and store_id:
            store = Store.objects.get(pk=store_id)
            store.is_risky = False
            store.risk_reason = ''
            store.save()
            messages.success(request, f'{store.name} risk işareti kaldırıldı.')
    
    context = {
        'risky_buyers': risky_buyers,
        'risky_sellers': risky_sellers,
        'frequent_returners': frequent_returners,
        'late_sellers': late_sellers,
    }
    return render(request, 'core/admin/risky_users.html', context)


@login_required
@admin_required
def admin_products(request):
    """Admin products management"""
    products = Product.objects.select_related('store', 'category').order_by('-created_at')
    
    # Filters
    status = request.GET.get('status')
    store_id = request.GET.get('store')
    
    if status:
        products = products.filter(status=status)
    if store_id:
        products = products.filter(store_id=store_id)
    
    paginator = Paginator(products, 20)
    page = request.GET.get('page')
    products = paginator.get_page(page)
    
    stores = Store.objects.all()
    
    return render(request, 'core/admin/products.html', {
        'products': products,
        'stores': stores,
    })


@login_required
@admin_required
def admin_product_edit(request, pk):
    """Admin edit product"""
    from products.forms import ProductForm
    
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Ürün güncellendi.')
            return redirect('core:admin_products')
    else:
        form = ProductForm(instance=product)
    
    return render(request, 'core/admin/product_edit.html', {
        'form': form,
        'product': product,
    })


@login_required
@admin_required
def admin_product_reports(request):
    """Admin product reports/complaints"""
    from products.models import ProductReport
    
    reports = ProductReport.objects.select_related(
        'product', 'product__store', 'reporter'
    ).order_by('-created_at')
    
    # Filter by status
    status = request.GET.get('status')
    if status:
        reports = reports.filter(status=status)
    else:
        reports = reports.filter(status=ProductReport.Status.PENDING)
    
    paginator = Paginator(reports, 20)
    page = request.GET.get('page')
    reports = paginator.get_page(page)
    
    return render(request, 'core/admin/product_reports.html', {'reports': reports})


@login_required
@admin_required
def admin_product_report_detail(request, pk):
    """Admin product report detail and decision"""
    from products.models import ProductReport
    
    report = get_object_or_404(ProductReport, pk=pk)
    
    if request.method == 'POST':
        decision = request.POST.get('decision')
        note = request.POST.get('note', '')
        
        if decision == 'user_right':
            report.status = ProductReport.Status.USER_RIGHT
            notification_title = 'Şikayetiniz Onaylandı'
            notification_msg = f'{report.product.name} ürünü hakkındaki şikayetiniz incelendi ve haklı bulundunuz.'
        elif decision == 'seller_right':
            report.status = ProductReport.Status.SELLER_RIGHT
            notification_title = 'Şikayet Sonucu'
            notification_msg = f'{report.product.name} ürünü hakkındaki şikayetiniz incelendi. Satıcı haklı bulundu.'
        else:
            report.status = ProductReport.Status.CLOSED
            notification_title = 'Şikayet Kapatıldı'
            notification_msg = f'{report.product.name} ürünü hakkındaki şikayetiniz kapatıldı.'
        
        report.admin_note = note
        report.reviewed_by = request.user
        report.reviewed_at = timezone.now()
        report.save()
        
        # Send notification to reporter
        Notification.objects.create(
            user=report.reporter,
            notification_type=Notification.Type.INFO,
            title=notification_title,
            message=notification_msg,
            link=f'/urunler/{report.product.slug}/'
        )
        
        messages.success(request, 'Karar verildi ve kullanıcıya bildirildi.')
        return redirect('core:admin_product_reports')
    
    return render(request, 'core/admin/product_report_detail.html', {'report': report})

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings
from django.utils import timezone
from django.core.paginator import Paginator
from django.db import transaction
from decimal import Decimal

from .models import Order, OrderItem, ReturnRequest, Dispute, CouponUsage, StockReservation
from products.models import Product, Coupon
from accounts.models import Notification, User


# ============ CART VIEWS ============

def get_cart(request):
    """Get cart from session"""
    return request.session.get(settings.CART_SESSION_ID, {})


def save_cart(request, cart):
    """Save cart to session"""
    request.session[settings.CART_SESSION_ID] = cart
    request.session.modified = True


def cart_view(request):
    """View cart"""
    cart_data = get_cart(request)
    cart_items = []
    total = Decimal('0')
    item_count = 0
    
    for product_id, item in cart_data.items():
        try:
            product = Product.objects.get(pk=product_id)
            quantity = item['quantity']
            item_total = product.current_price * quantity
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'variant_id': item.get('variant_id'),
                'total_price': item_total,
            })
            total += item_total
            item_count += quantity
        except Product.DoesNotExist:
            pass
    
    # Create a cart object with the structure expected by the template
    cart = {
        'items': cart_items,
        'total_price': total,
        'final_total': total,  # Will be adjusted if coupon applied
        'item_count': item_count,
    }
    
    return render(request, 'orders/cart.html', {
        'cart': cart,
        'cart_items': cart_items,  # Keep for backward compatibility
        'total': total,
    })


@require_POST
def add_to_cart(request, product_id):
    """Add product to cart"""
    product = get_object_or_404(Product, pk=product_id)
    quantity = int(request.POST.get('quantity', 1))
    variant_id = request.POST.get('variant_id')
    
    # Check if can purchase
    can_buy, msg = product.can_purchase(quantity)
    if not can_buy:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': msg})
        messages.error(request, msg)
        return redirect('products:product_detail', slug=product.slug)
    
    cart = get_cart(request)
    product_key = str(product_id)
    
    if product_key in cart:
        cart[product_key]['quantity'] += quantity
    else:
        cart[product_key] = {
            'quantity': quantity,
            'variant_id': variant_id,
        }
    
    save_cart(request, cart)
    cart_count = sum(item['quantity'] for item in cart.values())
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'cart_count': cart_count})
    
    messages.success(request, 'Ürün sepete eklendi.')
    return redirect('orders:cart')


@require_POST
def cart_update(request, product_id):
    """Update cart quantity"""
    cart = get_cart(request)
    product_key = str(product_id)
    quantity = int(request.POST.get('quantity', 1))
    
    if product_key in cart:
        if quantity > 0:
            cart[product_key]['quantity'] = quantity
        else:
            del cart[product_key]
        save_cart(request, cart)
    
    return redirect('orders:cart')


@require_POST
def cart_remove(request, product_id):
    """Remove from cart"""
    cart = get_cart(request)
    product_key = str(product_id)
    
    if product_key in cart:
        del cart[product_key]
        save_cart(request, cart)
    
    messages.success(request, 'Ürün sepetten çıkarıldı.')
    return redirect('orders:cart')


@require_POST
@login_required
def apply_coupon(request):
    """Apply coupon to cart"""
    code = request.POST.get('code', '').strip().upper()
    
    try:
        coupon = Coupon.objects.get(code=code)
    except Coupon.DoesNotExist:
        messages.error(request, 'Geçersiz kupon kodu.')
        return redirect('orders:cart')
    
    # Calculate cart total
    cart = get_cart(request)
    total = Decimal('0')
    for product_id, item in cart.items():
        try:
            product = Product.objects.get(pk=product_id)
            total += product.current_price * item['quantity']
        except Product.DoesNotExist:
            pass
    
    # Check validity
    is_valid, msg = coupon.is_valid(request.user, total)
    if not is_valid:
        messages.error(request, msg)
        return redirect('orders:cart')
    
    # Store coupon in session
    request.session['coupon_id'] = coupon.id
    request.session.modified = True
    
    messages.success(request, f'Kupon uygulandı: {coupon.name}')
    return redirect('orders:cart')


# ============ CHECKOUT ============

@login_required
def checkout(request):
    """Checkout page"""
    cart = get_cart(request)
    if not cart:
        messages.warning(request, 'Sepetiniz boş.')
        return redirect('orders:cart')
    
    cart_items = []
    subtotal = Decimal('0')
    
    for product_id, item in cart.items():
        try:
            product = Product.objects.get(pk=product_id)
            # Check stock again
            can_buy, msg = product.can_purchase(item['quantity'])
            if not can_buy:
                messages.error(request, f'{product.name}: {msg}')
                return redirect('orders:cart')
            
            item_total = product.current_price * item['quantity']
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'total': item_total,
            })
            subtotal += item_total
        except Product.DoesNotExist:
            pass
    
    # Coupon
    coupon = None
    coupon_discount = Decimal('0')
    coupon_id = request.session.get('coupon_id')
    if coupon_id:
        try:
            coupon = Coupon.objects.get(pk=coupon_id)
            is_valid, _ = coupon.is_valid(request.user, subtotal)
            if is_valid:
                coupon_discount = coupon.calculate_discount(subtotal)
        except Coupon.DoesNotExist:
            pass
    
    # Check campaign conflicts
    # Rule: Cannot use coupon if any item has seller campaign discount
    has_campaign = any(item['product'].has_active_discount for item in cart_items)
    if has_campaign and coupon:
        messages.warning(request, 'Kampanyalı ürünlere kupon uygulanamaz. Kupon kaldırıldı.')
        request.session.pop('coupon_id', None)
        coupon = None
        coupon_discount = Decimal('0')
    
    shipping_cost = Decimal('29.90') if subtotal < 500 else Decimal('0')
    total = subtotal - coupon_discount + shipping_cost
    
    return render(request, 'orders/checkout.html', {
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'total': total,
    })


@login_required
@require_POST
def checkout_confirm(request):
    """Confirm and create order"""
    cart = get_cart(request)
    if not cart:
        return redirect('orders:cart')
    
    with transaction.atomic():
        # Get cart items and calculate totals
        subtotal = Decimal('0')
        order_items_data = []
        
        for product_id, item in cart.items():
            product = Product.objects.select_for_update().get(pk=product_id)
            
            # Final stock check with lock
            can_buy, msg = product.can_purchase(item['quantity'])
            if not can_buy:
                messages.error(request, f'{product.name}: {msg}')
                return redirect('orders:cart')
            
            # Reserve stock
            if product.sale_type != Product.SaleType.PREORDER:
                product.reserve_stock(item['quantity'])
            
            item_total = product.current_price * item['quantity']
            order_items_data.append({
                'product': product,
                'quantity': item['quantity'],
                'unit_price': product.current_price,
                'total_price': item_total,
                'variant_id': item.get('variant_id'),
            })
            subtotal += item_total
        
        # Coupon
        coupon = None
        coupon_discount = Decimal('0')
        coupon_id = request.session.get('coupon_id')
        if coupon_id:
            try:
                coupon = Coupon.objects.get(pk=coupon_id)
                is_valid, _ = coupon.is_valid(request.user, subtotal)
                if is_valid:
                    coupon_discount = coupon.calculate_discount(subtotal)
            except Coupon.DoesNotExist:
                pass
        
        shipping_cost = Decimal('29.90') if subtotal < 500 else Decimal('0')
        total = subtotal - coupon_discount + shipping_cost
        
        # Create order
        order = Order.objects.create(
            buyer=request.user,
            shipping_address=request.POST.get('address', request.user.address),
            shipping_city=request.POST.get('city', request.user.city),
            shipping_phone=request.POST.get('phone', request.user.phone),
            shipping_name=request.POST.get('name', request.user.get_full_name() or request.user.username),
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            coupon=coupon,
            coupon_discount=coupon_discount,
            discount=coupon_discount,
            total=total,
            buyer_note=request.POST.get('note', ''),
        )
        order.set_payment_deadline()
        
        # Create order items
        for item_data in order_items_data:
            OrderItem.objects.create(
                order=order,
                product=item_data['product'],
                quantity=item_data['quantity'],
                unit_price=item_data['unit_price'],
                total_price=item_data['total_price'],
            )
            
            # Notify seller
            Notification.objects.create(
                user=item_data['product'].store.owner,
                notification_type=Notification.Type.ORDER,
                title='Yeni Sipariş',
                message=f'Sipariş #{order.order_number} - {item_data["product"].name}',
                link=f'/siparisler/satici/siparis/{order.items.last().id}/'
            )
        
        # Clear cart and coupon from session
        request.session[settings.CART_SESSION_ID] = {}
        request.session.pop('coupon_id', None)
        request.session.modified = True
    
    # Simulate payment (in real app, redirect to payment gateway)
    return redirect('orders:checkout_success', order_number=order.order_number)


@login_required
def checkout_success(request, order_number):
    """Payment success page"""
    order = get_object_or_404(Order, order_number=order_number, buyer=request.user)
    
    # Simulate payment confirmation
    if order.status == Order.Status.PENDING_PAYMENT:
        order.mark_as_paid()
        messages.success(request, f'Teşekkürler! Siparişinizi hazırlıyoruz. Siparişinizin ilerlemesini görmek için şu kodu kullanabilirsiniz: {order.order_number}')
    
    return render(request, 'orders/success.html', {'order': order})


# ============ ORDER VIEWS ============

@login_required
def order_list(request):
    """List user orders"""
    orders = Order.objects.filter(buyer=request.user).order_by('-created_at')
    
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    paginator = Paginator(orders, 10)
    page = request.GET.get('page')
    orders = paginator.get_page(page)
    
    return render(request, 'orders/list.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    """Order detail"""
    order = get_object_or_404(Order, order_number=order_number, buyer=request.user)
    return render(request, 'orders/detail.html', {'order': order})


@login_required
@require_POST
def order_cancel(request, order_number):
    """Cancel order"""
    order = get_object_or_404(Order, order_number=order_number, buyer=request.user)
    
    # Can only cancel pending or paid orders
    if order.status not in [Order.Status.PENDING_PAYMENT, Order.Status.PAID]:
        messages.error(request, 'Bu sipariş iptal edilemez.')
        return redirect('orders:detail', order_number=order_number)
    
    # If already shipped, need to request return
    if order.status == Order.Status.SHIPPED:
        messages.info(request, 'Sipariş kargoya verilmiş. İade talep etmeniz gerekiyor.')
        return redirect('orders:detail', order_number=order_number)
    
    reason = request.POST.get('reason', '')
    order.cancel(reason)
    
    # Invalidate coupon usage
    if order.coupon:
        CouponUsage.objects.filter(order=order).update(is_invalidated=True)
    
    messages.success(request, 'Sipariş iptal edildi.')
    return redirect('orders:list')


# ============ RETURN VIEWS ============

@login_required
def return_request(request, item_id):
    """Request return for an order item"""
    from .forms import ReturnRequestForm
    
    item = get_object_or_404(OrderItem, pk=item_id, order__buyer=request.user)
    
    # Can only return delivered items
    if item.status != OrderItem.Status.DELIVERED:
        messages.error(request, 'Bu ürün için iade talep edemezsiniz.')
        return redirect('orders:detail', order_number=item.order.order_number)
    
    if request.method == 'POST':
        form = ReturnRequestForm(request.POST, request.FILES)
        if form.is_valid():
            return_req = form.save(commit=False)
            return_req.order_item = item
            return_req.save()
            
            # Handle images
            from .models import ReturnImage
            images = request.FILES.getlist('images')
            for img in images:
                ReturnImage.objects.create(return_request=return_req, image=img)
            
            item.status = OrderItem.Status.RETURN_REQUESTED
            item.save()
            
            # Notify seller
            Notification.objects.create(
                user=item.product.store.owner,
                notification_type=Notification.Type.ORDER,
                title='Yeni İade Talebi',
                message=f'{item.product.name} için iade talep edildi.',
                link=f'/siparisler/satici/iade/{return_req.id}/'
            )
            
            messages.success(request, 'İade talebiniz gönderildi.')
            return redirect('orders:return_detail', pk=return_req.pk)
    else:
        form = ReturnRequestForm()
    
    return render(request, 'orders/return_form.html', {'form': form, 'item': item})


@login_required
def return_detail(request, pk):
    """View return request detail"""
    return_req = get_object_or_404(
        ReturnRequest,
        pk=pk,
        order_item__order__buyer=request.user
    )
    return render(request, 'orders/return_detail.html', {'return_request': return_req})


@login_required
@require_POST
def open_dispute(request, pk):
    """Open dispute for rejected return"""
    return_req = get_object_or_404(
        ReturnRequest,
        pk=pk,
        order_item__order__buyer=request.user,
        status=ReturnRequest.Status.REJECTED
    )
    
    return_req.open_dispute()
    
    # Notify admins
    admins = User.objects.filter(role=User.Role.ADMIN)
    for admin in admins:
        Notification.objects.create(
            user=admin,
            notification_type=Notification.Type.DISPUTE,
            title='Yeni Anlaşmazlık',
            message=f'İade #{return_req.id} için anlaşmazlık açıldı.',
            link=f'/yonetim/anlaşmazlik/{return_req.disputes.first().id}/'
        )
    
    messages.info(request, 'Anlaşmazlık açıldı. Admin inceleyecek.')
    return redirect('orders:return_detail', pk=pk)


# ============ SELLER VIEWS ============

def seller_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_seller:
            messages.error(request, 'Bu sayfaya erişim yetkiniz yok.')
            return redirect('core:home')
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required
@seller_required
def seller_orders(request):
    """List orders for seller"""
    store = request.user.store
    items = OrderItem.objects.filter(product__store=store).select_related('order', 'product')
    
    status_filter = request.GET.get('status')
    if status_filter:
        items = items.filter(status=status_filter)
    
    items = items.order_by('-created_at')
    
    paginator = Paginator(items, 20)
    page = request.GET.get('page')
    items = paginator.get_page(page)
    
    return render(request, 'orders/seller/list.html', {'items': items})


@login_required
@seller_required
def seller_order_item(request, item_id):
    """View order item detail"""
    item = get_object_or_404(OrderItem, pk=item_id, product__store=request.user.store)
    return render(request, 'orders/seller/item_detail.html', {'item': item})


@login_required
@seller_required
@require_POST
def seller_ship_item(request, item_id):
    """Ship an order item"""
    item = get_object_or_404(OrderItem, pk=item_id, product__store=request.user.store)
    
    if item.status != OrderItem.Status.PROCESSING:
        messages.error(request, 'Bu sipariş kargoya verilemez.')
        return redirect('orders:seller_order_item', item_id=item_id)
    
    tracking = request.POST.get('tracking_number')
    carrier = request.POST.get('carrier')
    est_delivery = request.POST.get('estimated_delivery')
    
    if not tracking or not carrier:
        messages.error(request, 'Kargo bilgileri gerekli.')
        return redirect('orders:seller_order_item', item_id=item_id)
    
    item.ship(tracking, carrier, est_delivery)
    
    # Notify buyer
    Notification.objects.create(
        user=item.order.buyer,
        notification_type=Notification.Type.ORDER,
        title='Siparişiniz Kargoda',
        message=f'{item.product.name} kargoya verildi. Takip: {tracking}',
        link=f'/siparisler/{item.order.order_number}/'
    )
    
    messages.success(request, 'Sipariş kargoya verildi.')
    return redirect('orders:seller_orders')


@login_required
@seller_required
def seller_return_detail(request, pk):
    """View return request as seller"""
    return_req = get_object_or_404(
        ReturnRequest,
        pk=pk,
        order_item__product__store=request.user.store
    )
    return render(request, 'orders/seller/return_detail.html', {'return_request': return_req})


@login_required
@seller_required
@require_POST
def seller_return_approve(request, pk):
    """Approve return request"""
    return_req = get_object_or_404(
        ReturnRequest,
        pk=pk,
        order_item__product__store=request.user.store,
        status=ReturnRequest.Status.PENDING
    )
    
    response = request.POST.get('response', '')
    return_req.approve(response)
    
    # Notify buyer
    Notification.objects.create(
        user=return_req.order_item.order.buyer,
        notification_type=Notification.Type.SUCCESS,
        title='İade Talebiniz Onaylandı',
        message=f'{return_req.order_item.product.name} için iade onaylandı.',
        link=f'/siparisler/iade/{return_req.id}/'
    )
    
    messages.success(request, 'İade talebi onaylandı.')
    return redirect('orders:seller_orders')


@login_required
@seller_required
@require_POST
def seller_return_reject(request, pk):
    """Reject return request"""
    return_req = get_object_or_404(
        ReturnRequest,
        pk=pk,
        order_item__product__store=request.user.store,
        status=ReturnRequest.Status.PENDING
    )
    
    reason = request.POST.get('reason', '')
    if not reason:
        messages.error(request, 'Red sebebi belirtmelisiniz.')
        return redirect('orders:seller_return', pk=pk)
    
    return_req.reject(reason)
    
    # Notify buyer
    Notification.objects.create(
        user=return_req.order_item.order.buyer,
        notification_type=Notification.Type.WARNING,
        title='İade Talebiniz Reddedildi',
        message=f'{return_req.order_item.product.name} için iade reddedildi. Anlaşmazlık açabilirsiniz.',
        link=f'/siparisler/iade/{return_req.id}/'
    )
    
    messages.info(request, 'İade talebi reddedildi.')
    return redirect('orders:seller_orders')


@require_POST
def cart_clear(request):
    """Clear the cart"""
    request.session[settings.CART_SESSION_ID] = {}
    request.session.modified = True
    messages.success(request, 'Sepetiniz temizlendi.')
    return redirect('orders:cart')

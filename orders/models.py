from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
import uuid
import random
import string


class Order(models.Model):
    """Main order model - can contain items from multiple sellers"""
    
    class Status(models.TextChoices):
        PENDING_PAYMENT = 'pending_payment', 'Ödeme Bekliyor'
        PAID = 'paid', 'Ödendi'
        PROCESSING = 'processing', 'Hazırlanıyor'
        PARTIALLY_SHIPPED = 'partially_shipped', 'Kısmen Kargoda'
        SHIPPED = 'shipped', 'Kargoda'
        DELIVERED = 'delivered', 'Teslim Edildi'
        COMPLETED = 'completed', 'Tamamlandı'
        CANCELLED = 'cancelled', 'İptal Edildi'
        PARTIALLY_CANCELLED = 'partially_cancelled', 'Kısmen İptal'
    
    order_number = models.CharField(max_length=20, unique=True, verbose_name='Sipariş No')
    tracking_code = models.CharField(max_length=12, unique=True, blank=True, verbose_name='Takip Kodu')
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Alıcı'
    )
    
    # Shipping info
    shipping_address = models.TextField(verbose_name='Teslimat Adresi')
    shipping_city = models.CharField(max_length=100, verbose_name='Şehir')
    shipping_phone = models.CharField(max_length=20, verbose_name='Telefon')
    shipping_name = models.CharField(max_length=200, verbose_name='Alıcı Adı')
    
    # Pricing
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Ara Toplam')
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Kargo Ücreti')
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='İndirim')
    total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Toplam')
    
    # Coupon
    coupon = models.ForeignKey(
        'products.Coupon',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Kupon'
    )
    coupon_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Kupon İndirimi')
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING_PAYMENT,
        verbose_name='Durum'
    )
    
    # Payment timeout
    payment_deadline = models.DateTimeField(null=True, blank=True, verbose_name='Ödeme Son Tarihi')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='Ödeme Tarihi')
    
    # Notes
    buyer_note = models.TextField(blank=True, verbose_name='Alıcı Notu')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Sipariş'
        verbose_name_plural = 'Siparişler'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Sipariş #{self.order_number}"
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        if not self.tracking_code:
            self.tracking_code = self.generate_tracking_code()
        super().save(*args, **kwargs)
    
    def generate_tracking_code(self):
        """Generate unique tracking code"""
        while True:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
            if not Order.objects.filter(tracking_code=code).exists():
                return code
    
    @staticmethod
    def generate_order_number():
        """Generate unique order number"""
        import random
        import string
        prefix = timezone.now().strftime('%Y%m%d')
        suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"{prefix}{suffix}"
    
    def set_payment_deadline(self):
        """Set payment deadline based on settings"""
        timeout = getattr(settings, 'ORDER_PAYMENT_TIMEOUT', 30)
        self.payment_deadline = timezone.now() + timezone.timedelta(minutes=timeout)
        self.save()
    
    def is_payment_expired(self):
        """Check if payment deadline has passed"""
        if self.status != self.Status.PENDING_PAYMENT:
            return False
        if self.payment_deadline and timezone.now() > self.payment_deadline:
            return True
        return False
    
    def mark_as_paid(self):
        """Mark order as paid"""
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.save()
        
        # Confirm stock reservation
        for item in self.items.all():
            item.product.decrease_stock(item.quantity)
            item.status = OrderItem.Status.PROCESSING
            item.save()
        
        # Update coupon usage
        if self.coupon:
            CouponUsage.objects.create(
                coupon=self.coupon,
                user=self.buyer,
                order=self
            )
            self.coupon.usage_count += 1
            self.coupon.save()
    
    def cancel(self, reason=''):
        """Cancel entire order"""
        self.status = self.Status.CANCELLED
        self.save()
        
        for item in self.items.all():
            if item.status in [OrderItem.Status.PENDING, OrderItem.Status.PROCESSING]:
                item.cancel(reason)
    
    def update_status(self):
        """Update order status based on items"""
        items = self.items.all()
        statuses = [item.status for item in items]
        
        if all(s == OrderItem.Status.CANCELLED for s in statuses):
            self.status = self.Status.CANCELLED
        elif all(s == OrderItem.Status.DELIVERED for s in statuses):
            self.status = self.Status.DELIVERED
        elif all(s in [OrderItem.Status.SHIPPED, OrderItem.Status.DELIVERED] for s in statuses):
            self.status = self.Status.SHIPPED
        elif any(s == OrderItem.Status.SHIPPED for s in statuses):
            self.status = self.Status.PARTIALLY_SHIPPED
        elif any(s == OrderItem.Status.CANCELLED for s in statuses):
            self.status = self.Status.PARTIALLY_CANCELLED
        elif all(s == OrderItem.Status.PROCESSING for s in statuses):
            self.status = self.Status.PROCESSING
        
        self.save()
    
    def get_sellers(self):
        """Get all sellers in this order"""
        return set(item.product.store for item in self.items.all())


class OrderItem(models.Model):
    """Individual item in an order"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Beklemede'
        PROCESSING = 'processing', 'Hazırlanıyor'
        SHIPPED = 'shipped', 'Kargoda'
        DELIVERED = 'delivered', 'Teslim Edildi'
        CANCELLED = 'cancelled', 'İptal Edildi'
        RETURN_REQUESTED = 'return_requested', 'İade Talep Edildi'
        RETURN_APPROVED = 'return_approved', 'İade Onaylandı'
        RETURNED = 'returned', 'İade Edildi'
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name='Sipariş')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, verbose_name='Ürün')
    variant = models.ForeignKey(
        'products.ProductVariant',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Varyant'
    )
    
    quantity = models.PositiveIntegerField(default=1, verbose_name='Adet')
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Birim Fiyat')
    total_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Toplam')
    
    # Campaign discount applied
    campaign_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Kampanya İndirimi')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Durum'
    )
    
    # Shipping
    tracking_number = models.CharField(max_length=100, blank=True, verbose_name='Takip No')
    carrier = models.CharField(max_length=100, blank=True, verbose_name='Kargo Firması')
    shipped_at = models.DateTimeField(null=True, blank=True, verbose_name='Kargoya Verilme')
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name='Teslim Tarihi')
    estimated_delivery = models.DateField(null=True, blank=True, verbose_name='Tahmini Teslimat')
    
    # Seller notes
    seller_note = models.TextField(blank=True, verbose_name='Satıcı Notu')
    cancellation_reason = models.TextField(blank=True, verbose_name='İptal Sebebi')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Sipariş Kalemi'
        verbose_name_plural = 'Sipariş Kalemleri'
    
    def __str__(self):
        return f"{self.order.order_number} - {self.product.name}"
    
    def ship(self, tracking_number, carrier, estimated_delivery=None):
        """Ship the item"""
        self.status = self.Status.SHIPPED
        self.tracking_number = tracking_number
        self.carrier = carrier
        self.shipped_at = timezone.now()
        self.estimated_delivery = estimated_delivery
        self.save()
        
        # Update order status
        self.order.update_status()
        
        # Create automatic message
        from messaging.models import Message
        Message.create_auto_message(
            order_item=self,
            message_type='shipped',
            content=f"Siparişiniz kargoya verildi. Takip No: {tracking_number}"
        )
    
    def mark_delivered(self):
        """Mark item as delivered"""
        self.status = self.Status.DELIVERED
        self.delivered_at = timezone.now()
        self.save()
        self.order.update_status()
    
    def cancel(self, reason=''):
        """Cancel item"""
        if self.status not in [self.Status.PENDING, self.Status.PROCESSING]:
            return False
        
        self.status = self.Status.CANCELLED
        self.cancellation_reason = reason
        self.save()
        
        # Release stock
        self.product.release_stock(self.quantity)
        
        self.order.update_status()
        return True
    
    def is_late_delivery(self):
        """Check if delivery is late"""
        if self.estimated_delivery and self.status == self.Status.SHIPPED:
            return timezone.now().date() > self.estimated_delivery
        return False


class ReturnRequest(models.Model):
    """Return/Exchange request"""
    
    class Type(models.TextChoices):
        RETURN = 'return', 'İade'
        EXCHANGE = 'exchange', 'Değişim'
    
    class Reason(models.TextChoices):
        DEFECTIVE = 'defective', 'Ürün Arızalı/Hasarlı'
        NOT_AS_DESCRIBED = 'not_as_described', 'Ürün Açıklamaya Uygun Değil'
        WRONG_ITEM = 'wrong_item', 'Yanlış Ürün Gönderildi'
        CHANGED_MIND = 'changed_mind', 'Fikir Değişikliği'
        SIZE_ISSUE = 'size_issue', 'Beden/Boyut Uyumsuzluğu'
        OTHER = 'other', 'Diğer'
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Beklemede'
        APPROVED = 'approved', 'Onaylandı'
        REJECTED = 'rejected', 'Reddedildi'
        SHIPPING = 'shipping', 'Kargo Bekleniyor'
        RECEIVED = 'received', 'Teslim Alındı'
        COMPLETED = 'completed', 'Tamamlandı'
        DISPUTED = 'disputed', 'Anlaşmazlık'
    
    order_item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name='return_requests', verbose_name='Sipariş Kalemi')
    
    request_type = models.CharField(
        max_length=10,
        choices=Type.choices,
        default=Type.RETURN,
        verbose_name='Talep Tipi'
    )
    reason = models.CharField(
        max_length=20,
        choices=Reason.choices,
        verbose_name='Sebep'
    )
    description = models.TextField(verbose_name='Açıklama')
    
    quantity = models.PositiveIntegerField(default=1, verbose_name='Adet')
    
    # Exchange details
    exchange_variant = models.ForeignKey(
        'products.ProductVariant',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Değişim Varyantı'
    )
    
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Durum'
    )
    
    # Return shipping
    return_tracking = models.CharField(max_length=100, blank=True, verbose_name='İade Kargo Takip')
    return_carrier = models.CharField(max_length=100, blank=True, verbose_name='İade Kargo Firması')
    
    # Seller response
    seller_response = models.TextField(blank=True, verbose_name='Satıcı Yanıtı')
    rejected_reason = models.TextField(blank=True, verbose_name='Red Sebebi')
    
    # Admin intervention
    admin_decision = models.TextField(blank=True, verbose_name='Admin Kararı')
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='return_decisions',
        verbose_name='Karar Veren'
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'İade Talebi'
        verbose_name_plural = 'İade Talepleri'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"İade #{self.id} - {self.order_item.product.name}"
    
    def approve(self, seller_response=''):
        """Approve return request"""
        self.status = self.Status.APPROVED
        self.seller_response = seller_response
        self.save()
        
        self.order_item.status = OrderItem.Status.RETURN_APPROVED
        self.order_item.save()
    
    def reject(self, reason):
        """Reject return request"""
        self.status = self.Status.REJECTED
        self.rejected_reason = reason
        self.save()
    
    def open_dispute(self):
        """Open dispute for admin review"""
        self.status = self.Status.DISPUTED
        self.save()
        
        # Create dispute
        Dispute.objects.create(
            return_request=self,
            opened_by=self.order_item.order.buyer,
            reason='seller_rejected',
            description=f"Satıcı iade talebimi reddetti: {self.rejected_reason}"
        )
    
    def complete(self):
        """Complete the return"""
        self.status = self.Status.COMPLETED
        self.save()
        
        self.order_item.status = OrderItem.Status.RETURNED
        self.order_item.save()
        
        # Return stock
        self.order_item.product.increase_stock(self.quantity)
        self.order_item.product.return_count += 1
        self.order_item.product.save()


class ReturnImage(models.Model):
    """Images for return requests"""
    return_request = models.ForeignKey(
        ReturnRequest,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='İade Talebi'
    )
    image = models.ImageField(upload_to='returns/', verbose_name='Görsel')
    
    class Meta:
        verbose_name = 'İade Görseli'
        verbose_name_plural = 'İade Görselleri'


class Dispute(models.Model):
    """Dispute for admin resolution"""
    
    class Status(models.TextChoices):
        OPEN = 'open', 'Açık'
        UNDER_REVIEW = 'under_review', 'İnceleniyor'
        RESOLVED_BUYER = 'resolved_buyer', 'Alıcı Lehine Çözüldü'
        RESOLVED_SELLER = 'resolved_seller', 'Satıcı Lehine Çözüldü'
        CLOSED = 'closed', 'Kapatıldı'
    
    class Reason(models.TextChoices):
        NOT_DELIVERED = 'not_delivered', 'Ürün Teslim Edilmedi'
        NOT_AS_DESCRIBED = 'not_as_described', 'Ürün Açıklamaya Uygun Değil'
        SELLER_REJECTED = 'seller_rejected', 'Satıcı İadeyi Reddetti'
        DAMAGED = 'damaged', 'Ürün Hasarlı Geldi'
        OTHER = 'other', 'Diğer'
    
    order_item = models.ForeignKey(
        OrderItem,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='disputes',
        verbose_name='Sipariş Kalemi'
    )
    return_request = models.ForeignKey(
        ReturnRequest,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='disputes',
        verbose_name='İade Talebi'
    )
    
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='opened_disputes',
        verbose_name='Açan'
    )
    
    reason = models.CharField(
        max_length=20,
        choices=Reason.choices,
        verbose_name='Sebep'
    )
    description = models.TextField(verbose_name='Açıklama')
    
    # Seller defense
    seller_defense = models.TextField(blank=True, verbose_name='Satıcı Savunması')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        verbose_name='Durum'
    )
    
    # Admin resolution
    admin_notes = models.TextField(blank=True, verbose_name='Admin Notları')
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='resolved_disputes',
        verbose_name='Çözen'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Reopen tracking
    reopen_count = models.PositiveIntegerField(default=0, verbose_name='Yeniden Açılma')
    can_reopen = models.BooleanField(default=True, verbose_name='Yeniden Açılabilir')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Anlaşmazlık'
        verbose_name_plural = 'Anlaşmazlıklar'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Dispute #{self.id}"
    
    def resolve(self, admin_user, decision, notes=''):
        """Resolve dispute"""
        self.status = decision
        self.admin_notes = notes
        self.resolved_by = admin_user
        self.resolved_at = timezone.now()
        self.save()
        
        # Handle return request if exists
        if self.return_request:
            if decision == self.Status.RESOLVED_BUYER:
                self.return_request.status = ReturnRequest.Status.APPROVED
                self.return_request.admin_decision = notes
                self.return_request.decided_by = admin_user
                self.return_request.decided_at = timezone.now()
                self.return_request.save()


class CouponUsage(models.Model):
    """Track coupon usage"""
    coupon = models.ForeignKey('products.Coupon', on_delete=models.CASCADE, related_name='usages')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    used_at = models.DateTimeField(auto_now_add=True)
    
    # For handling returns - coupon becomes unusable after return
    is_invalidated = models.BooleanField(default=False, verbose_name='Geçersiz Kılındı')
    
    class Meta:
        verbose_name = 'Kupon Kullanımı'
        verbose_name_plural = 'Kupon Kullanımları'


class StockReservation(models.Model):
    """Track stock reservations during checkout"""
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='reservations')
    variant = models.ForeignKey('products.ProductVariant', on_delete=models.CASCADE, null=True, blank=True)
    session_key = models.CharField(max_length=100)
    quantity = models.PositiveIntegerField()
    reserved_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        verbose_name = 'Stok Rezervasyonu'
        verbose_name_plural = 'Stok Rezervasyonları'
    
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    @classmethod
    def cleanup_expired(cls):
        """Release expired reservations"""
        expired = cls.objects.filter(expires_at__lt=timezone.now())
        for res in expired:
            res.product.release_stock(res.quantity)
        expired.delete()

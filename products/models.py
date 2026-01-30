from django.db import models
from django.conf import settings
from django.utils import timezone
from decimal import Decimal


class Category(models.Model):
    """Product category"""
    name = models.CharField(max_length=100, verbose_name='Kategori Adı')
    slug = models.SlugField(max_length=100, unique=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='Üst Kategori'
    )
    description = models.TextField(blank=True, verbose_name='Açıklama')
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    order = models.PositiveIntegerField(default=0, verbose_name='Sıra')
    
    class Meta:
        verbose_name = 'Kategori'
        verbose_name_plural = 'Kategoriler'
        ordering = ['order', 'name']
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name


class Product(models.Model):
    """Main product model"""
    
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Aktif'
        INACTIVE = 'inactive', 'Pasif'
        OUT_OF_STOCK = 'out_of_stock', 'Stokta Yok'
        PREORDER = 'preorder', 'Ön Sipariş'
    
    class SaleType(models.TextChoices):
        NORMAL = 'normal', 'Normal Satış'
        PREORDER = 'preorder', 'Ön Sipariş'
        RESTRICTED = 'restricted', 'Kısıtlı Satış'
    
    store = models.ForeignKey(
        'stores.Store',
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Mağaza'
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='products',
        verbose_name='Kategori'
    )
    
    name = models.CharField(max_length=300, verbose_name='Ürün Adı')
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description = models.TextField(verbose_name='Açıklama')
    short_description = models.CharField(max_length=500, blank=True, verbose_name='Kısa Açıklama')
    
    # Pricing
    price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name='Fiyat')
    discount_price = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True,
        verbose_name='İndirimli Fiyat'
    )
    
    # Stock
    stock = models.PositiveIntegerField(default=0, verbose_name='Stok')
    reserved_stock = models.PositiveIntegerField(default=0, verbose_name='Rezerve Stok')
    
    # Status and type
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name='Durum'
    )
    sale_type = models.CharField(
        max_length=15,
        choices=SaleType.choices,
        default=SaleType.NORMAL,
        verbose_name='Satış Tipi'
    )
    
    # Pre-order settings
    preorder_date = models.DateField(null=True, blank=True, verbose_name='Ön Sipariş Kargo Tarihi')
    
    # Restriction settings
    restriction_reason = models.CharField(max_length=200, blank=True, verbose_name='Kısıtlama Sebebi')
    min_age = models.PositiveIntegerField(null=True, blank=True, verbose_name='Minimum Yaş')
    
    # Bundle product
    is_bundle = models.BooleanField(default=False, verbose_name='Paket Ürün')
    
    # Specs
    specs = models.JSONField(default=dict, blank=True, verbose_name='Özellikler')
    
    # Rating
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0, verbose_name='Puan')
    rating_count = models.PositiveIntegerField(default=0, verbose_name='Değerlendirme Sayısı')
    
    # Return stats
    return_count = models.PositiveIntegerField(default=0, verbose_name='İade Sayısı')
    
    # Flags
    is_featured = models.BooleanField(default=False, verbose_name='Öne Çıkan')
    
    # Primary Image
    primary_image = models.ImageField(
        upload_to='products/', 
        blank=True, 
        null=True, 
        verbose_name='Ana Resim'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Ürün'
        verbose_name_plural = 'Ürünler'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            import re
            # Turkish character replacement
            tr_map = str.maketrans({
                'ı': 'i', 'İ': 'I', 'ğ': 'g', 'Ğ': 'G',
                'ü': 'u', 'Ü': 'U', 'ş': 's', 'Ş': 'S',
                'ö': 'o', 'Ö': 'O', 'ç': 'c', 'Ç': 'C'
            })
            name_ascii = self.name.translate(tr_map)
            base_slug = slugify(name_ascii, allow_unicode=False)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
    
    @property
    def available_stock(self):
        """Stock available for purchase"""
        return max(0, self.stock - self.reserved_stock)
    
    @property
    def current_price(self):
        """Get current price (discount or regular)"""
        if self.discount_price and self.has_active_discount:
            return self.discount_price
        return self.price
    
    @property
    def has_active_discount(self):
        """Check if product has active discount"""
        if self.discount_price:
            # Check campaigns
            now = timezone.now()
            active_campaigns = self.campaigns.filter(
                is_active=True,
                start_date__lte=now,
                end_date__gte=now
            )
            return active_campaigns.exists() or self.discount_price < self.price
        return False
    
    @property
    def discount_percentage(self):
        """Calculate discount percentage"""
        if self.discount_price and self.price > 0:
            return int(((self.price - self.discount_price) / self.price) * 100)
        return 0
    
    @property
    def primary_image(self):
        """Get main product image"""
        img = self.images.filter(is_main=True).first()
        if not img:
            img = self.images.first()
        return img
    
    @property
    def final_price(self):
        """Return the final price after applying discount if available."""
        return self.discount_price if self.discount_price else self.price
    
    def can_purchase(self, quantity=1):
        """Check if product can be purchased"""
        if self.status not in [self.Status.ACTIVE, self.Status.PREORDER]:
            return False, "Ürün satışta değil"
        
        if self.sale_type == self.SaleType.PREORDER:
            return True, "Ön sipariş"
        
        if self.available_stock < quantity:
            return False, "Yeterli stok yok"
        
        return True, "OK"
    
    def reserve_stock(self, quantity):
        """Reserve stock for a pending order"""
        if self.available_stock >= quantity:
            self.reserved_stock += quantity
            self.save()
            return True
        return False
    
    def release_stock(self, quantity):
        """Release reserved stock"""
        self.reserved_stock = max(0, self.reserved_stock - quantity)
        self.save()
    
    def decrease_stock(self, quantity):
        """Decrease actual stock (after payment)"""
        self.stock = max(0, self.stock - quantity)
        self.reserved_stock = max(0, self.reserved_stock - quantity)
        self.save()
    
    def increase_stock(self, quantity):
        """Increase stock (after return)"""
        self.stock += quantity
        self.save()
    
    def update_rating(self):
        """Update product rating from reviews"""
        from reviews.models import Review
        reviews = Review.objects.filter(product=self, is_approved=True)
        if reviews.exists():
            self.rating = reviews.aggregate(models.Avg('rating'))['rating__avg']
            self.rating_count = reviews.count()
            self.save()


class ProductImage(models.Model):
    """Product images"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='Ürün'
    )
    image = models.ImageField(upload_to='products/', verbose_name='Görsel')
    alt_text = models.CharField(max_length=200, blank=True, verbose_name='Alt Metin')
    is_main = models.BooleanField(default=False, verbose_name='Ana Görsel')
    order = models.PositiveIntegerField(default=0, verbose_name='Sıra')
    
    class Meta:
        verbose_name = 'Ürün Görseli'
        verbose_name_plural = 'Ürün Görselleri'
        ordering = ['order']
    
    def __str__(self):
        return f"{self.product.name} - Görsel {self.order}"


class ProductVariant(models.Model):
    """Product variants (color, warranty, etc.)"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='variants',
        verbose_name='Ürün'
    )
    name = models.CharField(max_length=100, verbose_name='Varyant Adı')  # e.g., "Renk", "Garanti"
    value = models.CharField(max_length=100, verbose_name='Değer')  # e.g., "Siyah", "2 Yıl"
    price_modifier = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=0,
        verbose_name='Fiyat Farkı'
    )
    stock = models.PositiveIntegerField(default=0, verbose_name='Stok')
    sku = models.CharField(max_length=50, blank=True, verbose_name='SKU')
    
    class Meta:
        verbose_name = 'Ürün Varyantı'
        verbose_name_plural = 'Ürün Varyantları'
    
    def __str__(self):
        return f"{self.product.name} - {self.name}: {self.value}"
    
    @property
    def final_price(self):
        return self.product.current_price + self.price_modifier


class BundleItem(models.Model):
    """Items in a bundle product"""
    bundle = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='bundle_items',
        verbose_name='Paket Ürün'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='in_bundles',
        verbose_name='Ürün'
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Adet')
    
    class Meta:
        verbose_name = 'Paket İçeriği'
        verbose_name_plural = 'Paket İçerikleri'
    
    def __str__(self):
        return f"{self.bundle.name} - {self.product.name} x{self.quantity}"


class Campaign(models.Model):
    """Seller campaigns/discounts"""
    store = models.ForeignKey(
        'stores.Store',
        on_delete=models.CASCADE,
        related_name='campaigns',
        verbose_name='Mağaza'
    )
    name = models.CharField(max_length=200, verbose_name='Kampanya Adı')
    description = models.TextField(blank=True, verbose_name='Açıklama')
    
    discount_type = models.CharField(
        max_length=10,
        choices=[('percent', 'Yüzde'), ('amount', 'Tutar')],
        default='percent',
        verbose_name='İndirim Tipi'
    )
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='İndirim Değeri')
    
    products = models.ManyToManyField(Product, related_name='campaigns', verbose_name='Ürünler')
    
    start_date = models.DateTimeField(verbose_name='Başlangıç')
    end_date = models.DateTimeField(verbose_name='Bitiş')
    
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Kampanya'
        verbose_name_plural = 'Kampanyalar'
    
    def __str__(self):
        return f"{self.store.name} - {self.name}"
    
    @property
    def is_valid(self):
        now = timezone.now()
        return self.is_active and self.start_date <= now <= self.end_date


class Coupon(models.Model):
    """Platform coupons"""
    
    class Type(models.TextChoices):
        PERCENT = 'percent', 'Yüzde'
        AMOUNT = 'amount', 'Tutar'
    
    class Scope(models.TextChoices):
        ALL = 'all', 'Tüm Ürünler'
        CATEGORY = 'category', 'Kategori'
        FIRST_ORDER = 'first_order', 'İlk Sipariş'
    
    code = models.CharField(max_length=50, unique=True, verbose_name='Kupon Kodu')
    name = models.CharField(max_length=200, verbose_name='Kupon Adı')
    description = models.TextField(blank=True, verbose_name='Açıklama')
    
    coupon_type = models.CharField(
        max_length=10,
        choices=Type.choices,
        default=Type.PERCENT,
        verbose_name='İndirim Tipi'
    )
    discount_value = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='İndirim Değeri')
    
    scope = models.CharField(
        max_length=15,
        choices=Scope.choices,
        default=Scope.ALL,
        verbose_name='Kapsam'
    )
    categories = models.ManyToManyField(Category, blank=True, verbose_name='Kategoriler')
    
    min_order_amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        default=0,
        verbose_name='Minimum Sipariş Tutarı'
    )
    max_discount = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True,
        verbose_name='Maksimum İndirim'
    )
    
    usage_limit = models.PositiveIntegerField(null=True, blank=True, verbose_name='Kullanım Limiti')
    usage_count = models.PositiveIntegerField(default=0, verbose_name='Kullanım Sayısı')
    per_user_limit = models.PositiveIntegerField(default=1, verbose_name='Kullanıcı Başı Limit')
    
    start_date = models.DateTimeField(verbose_name='Başlangıç')
    end_date = models.DateTimeField(verbose_name='Bitiş')
    
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    
    # Track used coupons for returns
    is_single_use = models.BooleanField(default=False, verbose_name='Tek Kullanımlık')
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Oluşturan'
    )
    
    class Meta:
        verbose_name = 'Kupon'
        verbose_name_plural = 'Kuponlar'
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def is_valid(self, user=None, order_total=0):
        """Check if coupon is valid for use"""
        now = timezone.now()
        
        if not self.is_active:
            return False, "Kupon aktif değil"
        
        if not (self.start_date <= now <= self.end_date):
            return False, "Kupon geçerlilik süresi dışında"
        
        if self.usage_limit and self.usage_count >= self.usage_limit:
            return False, "Kupon kullanım limiti doldu"
        
        if order_total < self.min_order_amount:
            return False, f"Minimum sipariş tutarı: {self.min_order_amount} TL"
        
        if user and self.scope == self.Scope.FIRST_ORDER:
            from orders.models import Order
            if Order.objects.filter(buyer=user, status__in=['completed', 'delivered']).exists():
                return False, "Bu kupon sadece ilk sipariş için geçerli"
        
        if user:
            from orders.models import CouponUsage
            user_usage = CouponUsage.objects.filter(coupon=self, user=user).count()
            if user_usage >= self.per_user_limit:
                return False, "Bu kuponu daha fazla kullanamazsınız"
        
        return True, "OK"
    
    def calculate_discount(self, order_total):
        """Calculate discount amount"""
        if self.coupon_type == self.Type.PERCENT:
            discount = order_total * (self.discount_value / 100)
        else:
            discount = self.discount_value
        
        if self.max_discount:
            discount = min(discount, self.max_discount)
        
        return min(discount, order_total)


class Favorite(models.Model):
    """User favorite products"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
        verbose_name='Kullanıcı'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='favorited_by',
        verbose_name='Ürün'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Favori'
        verbose_name_plural = 'Favoriler'
        unique_together = ['user', 'product']
    
    def __str__(self):
        return f"{self.user.username} - {self.product.name}"


class ProductReport(models.Model):
    """Product report/complaint by users"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Beklemede'
        USER_RIGHT = 'user_right', 'Kullanıcı Haklı'
        SELLER_RIGHT = 'seller_right', 'Satıcı Haklı'
        CLOSED = 'closed', 'Kapatıldı'
    
    class Reason(models.TextChoices):
        FAKE = 'fake', 'Sahte Ürün'
        MISLEADING = 'misleading', 'Yanıltıcı Bilgi'
        INAPPROPRIATE = 'inappropriate', 'Uygunsuz İçerik'
        SCAM = 'scam', 'Dolandırıcılık'
        COPYRIGHT = 'copyright', 'Telif Hakkı İhlali'
        OTHER = 'other', 'Diğer'
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='Ürün'
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='product_reports',
        verbose_name='Şikayet Eden'
    )
    reason = models.CharField(
        max_length=20,
        choices=Reason.choices,
        verbose_name='Sebep'
    )
    description = models.TextField(verbose_name='Açıklama')
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Durum'
    )
    admin_note = models.TextField(blank=True, verbose_name='Admin Notu')
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_reports',
        verbose_name='İnceleyen'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Ürün Şikayeti'
        verbose_name_plural = 'Ürün Şikayetleri'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.product.name} - {self.get_reason_display()}"

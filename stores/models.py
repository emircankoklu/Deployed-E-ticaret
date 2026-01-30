from django.db import models
from django.conf import settings
from django.utils import timezone


class Store(models.Model):
    """Seller store/shop model"""
    
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Aktif'
        SUSPENDED = 'suspended', 'Askıda'
        UNDER_REVIEW = 'under_review', 'İncelemede'
        CLOSED = 'closed', 'Kapalı'
    
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='store',
        verbose_name='Sahip'
    )
    name = models.CharField(max_length=200, verbose_name='Mağaza Adı')
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(verbose_name='Açıklama')
    logo = models.ImageField(upload_to='store_logos/', blank=True, null=True, verbose_name='Logo')
    banner = models.ImageField(upload_to='store_banners/', blank=True, null=True, verbose_name='Banner')
    
    # Business info
    tax_number = models.CharField(max_length=20, verbose_name='Vergi Numarası')
    address = models.TextField(blank=True, verbose_name='Adres')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Telefon')
    email = models.EmailField(blank=True, verbose_name='E-posta')
    
    # Status
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name='Durum'
    )
    suspension_reason = models.TextField(blank=True, verbose_name='Askıya Alma Sebebi')
    suspended_at = models.DateTimeField(null=True, blank=True)
    review_reason = models.TextField(blank=True, verbose_name='İnceleme Sebebi')
    
    # Risk tracking
    is_risky = models.BooleanField(default=False, verbose_name='Riskli Satıcı')
    risk_reason = models.TextField(blank=True, verbose_name='Risk Sebebi')
    late_shipment_count = models.PositiveIntegerField(default=0, verbose_name='Geç Kargo Sayısı')
    
    # Ratings
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0, verbose_name='Puan')
    rating_count = models.PositiveIntegerField(default=0, verbose_name='Değerlendirme Sayısı')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Mağaza'
        verbose_name_plural = 'Mağazalar'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Store.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE
    
    @property
    def can_receive_orders(self):
        """Can receive new orders"""
        return self.status == self.Status.ACTIVE
    
    @property
    def can_create_campaigns(self):
        """Can create new campaigns"""
        return self.status == self.Status.ACTIVE
    
    def suspend(self, reason=''):
        """Suspend store - can't receive new orders but must complete existing"""
        self.status = self.Status.SUSPENDED
        self.suspension_reason = reason
        self.suspended_at = timezone.now()
        self.save()
    
    def activate(self):
        """Reactivate store"""
        self.status = self.Status.ACTIVE
        self.suspension_reason = ''
        self.suspended_at = None
        self.save()
    
    def set_under_review(self, reason=''):
        """Put store under review"""
        self.status = self.Status.UNDER_REVIEW
        self.review_reason = reason
        self.save()
    
    def update_rating(self):
        """Update store rating from reviews"""
        from reviews.models import Review
        reviews = Review.objects.filter(
            product__store=self,
            is_approved=True
        )
        if reviews.exists():
            self.rating = reviews.aggregate(models.Avg('rating'))['rating__avg']
            self.rating_count = reviews.count()
            self.save()
    
    def get_late_shipment_ratio(self):
        """Get ratio of late shipments"""
        from orders.models import OrderItem
        total = OrderItem.objects.filter(product__store=self).count()
        if total == 0:
            return 0
        return (self.late_shipment_count / total) * 100

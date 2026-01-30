from django.db import models
from django.conf import settings
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class Review(models.Model):
    """Product review"""
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Ürün'
    )
    order_item = models.OneToOneField(
        'orders.OrderItem',
        on_delete=models.CASCADE,
        related_name='review',
        verbose_name='Sipariş Kalemi'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Kullanıcı'
    )
    
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Puan'
    )
    title = models.CharField(max_length=200, blank=True, verbose_name='Başlık')
    comment = models.TextField(verbose_name='Yorum')
    
    # Pros and cons
    pros = models.TextField(blank=True, verbose_name='Artılar')
    cons = models.TextField(blank=True, verbose_name='Eksiler')
    
    # Approval status
    is_approved = models.BooleanField(default=True, verbose_name='Onaylı')
    approval_status = models.CharField(
        max_length=15,
        choices=[
            ('pending', 'Beklemede'),
            ('approved', 'Onaylı'),
            ('rejected', 'Reddedildi'),
        ],
        default='approved',
        verbose_name='Onay Durumu'
    )
    rejection_reason = models.TextField(blank=True, verbose_name='Red Sebebi')
    moderated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='moderated_reviews',
        verbose_name='Moderatör'
    )
    moderated_at = models.DateTimeField(null=True, blank=True)
    
    # Edit window
    can_edit_until = models.DateTimeField(verbose_name='Düzenleme Süresi')
    is_edited = models.BooleanField(default=False, verbose_name='Düzenlendi')
    edit_count = models.PositiveIntegerField(default=0, verbose_name='Düzenleme Sayısı')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Değerlendirme'
        verbose_name_plural = 'Değerlendirmeler'
        ordering = ['-created_at']
        unique_together = ['order_item', 'user']
    
    def __str__(self):
        return f"{self.user.username} - {self.product.name} ({self.rating}★)"
    
    def save(self, *args, **kwargs):
        if not self.pk:
            # Set edit window (e.g., 7 days)
            self.can_edit_until = timezone.now() + timezone.timedelta(days=7)
        super().save(*args, **kwargs)
        
        # Update product rating
        self.product.update_rating()
    
    @property
    def can_edit(self):
        """Check if review can still be edited"""
        return timezone.now() < self.can_edit_until and self.edit_count < 3
    
    def reject(self, admin_user, reason):
        """Reject review with reason"""
        self.is_approved = False
        self.approval_status = 'rejected'
        self.rejection_reason = reason
        self.moderated_by = admin_user
        self.moderated_at = timezone.now()
        self.save()


class ReviewImage(models.Model):
    """Review images"""
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='Değerlendirme'
    )
    image = models.ImageField(upload_to='reviews/', verbose_name='Görsel')
    
    class Meta:
        verbose_name = 'Değerlendirme Görseli'
        verbose_name_plural = 'Değerlendirme Görselleri'


class ReviewReply(models.Model):
    """Seller reply to review"""
    review = models.OneToOneField(
        Review,
        on_delete=models.CASCADE,
        related_name='reply',
        verbose_name='Değerlendirme'
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='review_replies',
        verbose_name='Satıcı'
    )
    content = models.TextField(verbose_name='Yanıt')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Değerlendirme Yanıtı'
        verbose_name_plural = 'Değerlendirme Yanıtları'
    
    def __str__(self):
        return f"Yanıt: {self.review}"


class ReviewReport(models.Model):
    """Report inappropriate reviews"""
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='Değerlendirme'
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='Bildiren'
    )
    
    reason = models.CharField(
        max_length=20,
        choices=[
            ('inappropriate', 'Uygunsuz İçerik'),
            ('spam', 'Spam'),
            ('fake', 'Sahte Değerlendirme'),
            ('offensive', 'Hakaret İçeriyor'),
            ('misleading', 'Yanıltıcı'),
            ('other', 'Diğer'),
        ],
        verbose_name='Sebep'
    )
    description = models.TextField(blank=True, verbose_name='Açıklama')
    
    status = models.CharField(
        max_length=15,
        choices=[
            ('pending', 'Beklemede'),
            ('reviewed', 'İncelendi'),
            ('action_taken', 'İşlem Yapıldı'),
            ('dismissed', 'Reddedildi'),
        ],
        default='pending',
        verbose_name='Durum'
    )
    
    admin_note = models.TextField(blank=True, verbose_name='Admin Notu')
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='handled_reports',
        verbose_name='İşlem Yapan'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    handled_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Değerlendirme Bildirimi'
        verbose_name_plural = 'Değerlendirme Bildirimleri'
        unique_together = ['review', 'reported_by']
    
    def __str__(self):
        return f"Bildirim: {self.review} - {self.get_reason_display()}"

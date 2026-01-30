from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Custom User model with role-based access"""
    
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        SELLER = 'seller', 'Satıcı'
        BUYER = 'buyer', 'Alıcı'
    
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.BUYER,
        verbose_name='Rol'
    )
    phone = models.CharField(max_length=20, blank=True, verbose_name='Telefon')
    address = models.TextField(blank=True, verbose_name='Adres')
    city = models.CharField(max_length=100, blank=True, verbose_name='Şehir')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='Profil Fotoğrafı')
    
    # Risk tracking
    is_risky = models.BooleanField(default=False, verbose_name='Riskli Kullanıcı')
    risk_reason = models.TextField(blank=True, verbose_name='Risk Sebebi')
    risk_marked_at = models.DateTimeField(null=True, blank=True)
    
    # IP tracking for suspicious behavior
    last_ip = models.GenericIPAddressField(null=True, blank=True)
    registration_ip = models.GenericIPAddressField(null=True, blank=True)
    
    # Ban status
    is_banned = models.BooleanField(default=False, verbose_name='Yasaklı')
    ban_reason = models.TextField(blank=True, verbose_name='Yasaklama Sebebi')
    banned_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = 'Kullanıcı'
        verbose_name_plural = 'Kullanıcılar'
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser
    
    @property
    def is_seller(self):
        return self.role == self.Role.SELLER
    
    @property
    def is_buyer(self):
        return self.role == self.Role.BUYER
    
    def get_return_count_last_30_days(self):
        """Get number of returns in last 30 days"""
        from orders.models import ReturnRequest
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        return ReturnRequest.objects.filter(
            order__buyer=self,
            created_at__gte=thirty_days_ago
        ).count()


class SellerApplication(models.Model):
    """Seller application for admin approval"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Beklemede'
        APPROVED = 'approved', 'Onaylandı'
        REJECTED = 'rejected', 'Reddedildi'
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='seller_applications')
    company_name = models.CharField(max_length=200, verbose_name='Şirket/Mağaza Adı')
    tax_number = models.CharField(max_length=20, verbose_name='Vergi Numarası')
    description = models.TextField(verbose_name='Açıklama')
    
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Durum'
    )
    
    admin_note = models.TextField(blank=True, verbose_name='Admin Notu')
    reviewed_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reviewed_applications'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Satıcı Başvurusu'
        verbose_name_plural = 'Satıcı Başvuruları'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.company_name}"
    
    def approve(self, admin_user, note=''):
        """Approve seller application"""
        self.status = self.Status.APPROVED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.admin_note = note
        self.save()
        
        # Update user role to seller
        self.user.role = User.Role.SELLER
        self.user.save()
        
        # Create store for seller
        from stores.models import Store
        Store.objects.create(
            owner=self.user,
            name=self.company_name,
            description=self.description,
            tax_number=self.tax_number
        )
    
    def reject(self, admin_user, note=''):
        """Reject seller application"""
        self.status = self.Status.REJECTED
        self.reviewed_by = admin_user
        self.reviewed_at = timezone.now()
        self.admin_note = note
        self.save()


class Notification(models.Model):
    """User notifications"""
    
    class Type(models.TextChoices):
        INFO = 'info', 'Bilgi'
        SUCCESS = 'success', 'Başarı'
        WARNING = 'warning', 'Uyarı'
        ERROR = 'error', 'Hata'
        ORDER = 'order', 'Sipariş'
        MESSAGE = 'message', 'Mesaj'
        DISPUTE = 'dispute', 'Anlaşmazlık'
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(
        max_length=10,
        choices=Type.choices,
        default=Type.INFO,
        verbose_name='Tip'
    )
    title = models.CharField(max_length=200, verbose_name='Başlık')
    message = models.TextField(verbose_name='Mesaj')
    link = models.CharField(max_length=500, blank=True, verbose_name='Link')
    
    is_read = models.BooleanField(default=False, verbose_name='Okundu')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Bildirim'
        verbose_name_plural = 'Bildirimler'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"

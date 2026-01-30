from django.db import models
from django.conf import settings
from django.utils import timezone


class Conversation(models.Model):
    """Conversation between buyer and seller - tied to an order"""
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Sipariş'
    )
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='buyer_conversations',
        verbose_name='Alıcı'
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seller_conversations',
        verbose_name='Satıcı'
    )
    
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    
    # Moderation
    is_flagged = models.BooleanField(default=False, verbose_name='İşaretli')
    flagged_reason = models.TextField(blank=True, verbose_name='İşaret Sebebi')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Konuşma'
        verbose_name_plural = 'Konuşmalar'
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"Konuşma #{self.id} - Sipariş {self.order.order_number}"
    
    def get_unread_count(self, user):
        """Get unread message count for user"""
        return self.messages.filter(is_read=False).exclude(sender=user).count()


class Message(models.Model):
    """Individual message in a conversation"""
    
    class Type(models.TextChoices):
        USER = 'user', 'Kullanıcı Mesajı'
        SYSTEM = 'system', 'Sistem Mesajı'
        AUTO = 'auto', 'Otomatik Mesaj'
    
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Konuşma'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name='sent_messages',
        verbose_name='Gönderen'
    )
    
    message_type = models.CharField(
        max_length=10,
        choices=Type.choices,
        default=Type.USER,
        verbose_name='Mesaj Tipi'
    )
    content = models.TextField(verbose_name='İçerik')
    
    # Moderation
    is_flagged = models.BooleanField(default=False, verbose_name='İşaretli')
    is_hidden = models.BooleanField(default=False, verbose_name='Gizli')
    moderation_note = models.TextField(blank=True, verbose_name='Moderasyon Notu')
    
    is_read = models.BooleanField(default=False, verbose_name='Okundu')
    read_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Mesaj'
        verbose_name_plural = 'Mesajlar'
        ordering = ['created_at']
    
    def __str__(self):
        return f"Mesaj #{self.id}"
    
    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()
    
    @classmethod
    def create_auto_message(cls, order_item, message_type, content):
        """Create automatic message (e.g., when item is shipped)"""
        from orders.models import OrderItem
        
        # Get or create conversation
        conversation, _ = Conversation.objects.get_or_create(
            order=order_item.order,
            buyer=order_item.order.buyer,
            seller=order_item.product.store.owner
        )
        
        return cls.objects.create(
            conversation=conversation,
            message_type=cls.Type.AUTO,
            content=content
        )
    
    def check_aggressive_content(self):
        """Check for aggressive/inappropriate content"""
        # Simple keyword check - in production, use ML/AI
        bad_words = ['küfür', 'hakaret', 'aptal', 'salak']  # Add more
        content_lower = self.content.lower()
        
        for word in bad_words:
            if word in content_lower:
                self.is_flagged = True
                self.save()
                
                # Notify admin
                from accounts.models import Notification, User
                admins = User.objects.filter(role=User.Role.ADMIN)
                for admin in admins:
                    Notification.objects.create(
                        user=admin,
                        notification_type=Notification.Type.WARNING,
                        title='Uygunsuz İçerik Tespit Edildi',
                        message=f'Mesaj #{self.id} uygunsuz içerik içeriyor olabilir.',
                        link=f'/admin/messaging/message/{self.id}/'
                    )
                return True
        return False


class AutoMessage(models.Model):
    """Auto message templates for sellers"""
    store = models.ForeignKey(
        'stores.Store',
        on_delete=models.CASCADE,
        related_name='auto_messages',
        verbose_name='Mağaza'
    )
    
    trigger = models.CharField(
        max_length=20,
        choices=[
            ('shipped', 'Kargoya Verilince'),
            ('delivered', 'Teslim Edilince'),
            ('order_received', 'Sipariş Alınınca'),
        ],
        verbose_name='Tetikleyici'
    )
    
    content = models.TextField(verbose_name='Mesaj İçeriği')
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    
    class Meta:
        verbose_name = 'Otomatik Mesaj'
        verbose_name_plural = 'Otomatik Mesajlar'
    
    def __str__(self):
        return f"{self.store.name} - {self.get_trigger_display()}"

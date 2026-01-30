from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, ProductImage, ProductVariant


class ProductImageInline(admin.TabularInline):
    """Inline admin for product images"""
    model = ProductImage
    extra = 1
    fields = ['image', 'image_preview', 'alt_text', 'is_main', 'order']
    readonly_fields = ['image_preview']
    ordering = ['order']
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" height="100" style="object-fit: cover;" />', obj.image.url)
        return "Görsel yok"
    image_preview.short_description = 'Önizleme'


class ProductVariantInline(admin.TabularInline):
    """Inline admin for product variants"""
    model = ProductVariant
    extra = 0
    fields = ['name', 'value', 'price_modifier', 'stock', 'sku']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'order']
    list_filter = ['is_active', 'parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    ordering = ['order', 'name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'store', 'category', 'price', 'discount_price', 'stock', 'status', 'image_preview']
    list_filter = ['status', 'sale_type', 'category', 'store', 'is_featured']
    search_fields = ['name', 'description', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['rating', 'rating_count', 'return_count', 'created_at', 'updated_at', 'main_image_preview']
    inlines = [ProductImageInline, ProductVariantInline]
    
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('store', 'category', 'name', 'slug', 'description', 'short_description')
        }),
        ('Görsel', {
            'fields': ('main_image_preview',),
            'description': 'Ana görseli aşağıdaki "Ürün Görselleri" bölümünden ekleyebilirsiniz.'
        }),
        ('Fiyatlandırma', {
            'fields': ('price', 'discount_price')
        }),
        ('Stok', {
            'fields': ('stock', 'reserved_stock')
        }),
        ('Durum', {
            'fields': ('status', 'sale_type', 'is_featured', 'is_bundle')
        }),
        ('Ön Sipariş', {
            'fields': ('preorder_date',),
            'classes': ('collapse',)
        }),
        ('Kısıtlamalar', {
            'fields': ('restriction_reason', 'min_age'),
            'classes': ('collapse',)
        }),
        ('Özellikler', {
            'fields': ('specs',),
            'classes': ('collapse',)
        }),
        ('İstatistikler', {
            'fields': ('rating', 'rating_count', 'return_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        primary = obj.images.filter(is_main=True).first() or obj.images.first()
        if primary and primary.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', primary.image.url)
        return "—"
    image_preview.short_description = 'Görsel'
    
    def main_image_preview(self, obj):
        primary = obj.images.filter(is_main=True).first() or obj.images.first()
        if primary and primary.image:
            return format_html('<img src="{}" width="200" height="200" style="object-fit: contain; border: 1px solid #ddd; padding: 5px;" />', primary.image.url)
        return "Henüz görsel eklenmedi"
    main_image_preview.short_description = 'Ana Görsel Önizleme'


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'image_preview', 'is_main', 'order']
    list_filter = ['is_main', 'product__store']
    search_fields = ['product__name', 'alt_text']
    list_editable = ['is_main', 'order']
    ordering = ['product', 'order']
    
    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="80" height="80" style="object-fit: cover;" />', obj.image.url)
        return "Görsel yok"
    image_preview.short_description = 'Önizleme'


from .models import ProductReport
from accounts.models import Notification
from django.utils import timezone

@admin.register(ProductReport)
class ProductReportAdmin(admin.ModelAdmin):
    list_display = ['product', 'reporter', 'reason', 'status', 'created_at', 'reviewed_by']
    list_filter = ['status', 'reason', 'created_at']
    search_fields = ['product__name', 'reporter__username', 'description']
    readonly_fields = ['product', 'reporter', 'reason', 'description', 'created_at', 'reviewed_at', 'reviewed_by']
    ordering = ['-created_at']
    actions = ['mark_user_right', 'mark_seller_right', 'close_report']
    
    fieldsets = (
        ('Şikayet Bilgileri', {
            'fields': ('product', 'reporter', 'reason', 'description', 'created_at')
        }),
        ('Admin Kararı', {
            'fields': ('status', 'admin_note')
        }),
        ('İnceleme Bilgileri', {
            'fields': ('reviewed_by', 'reviewed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if change and 'status' in form.changed_data:
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
            
            # Kullanıcıya bildirim gönder
            if obj.status == ProductReport.Status.USER_RIGHT:
                title = 'Şikayetiniz Haklı Bulundu'
                message = f'"{obj.product.name}" ürünü hakkındaki şikayetiniz incelendi ve haklı bulundunuz. {obj.admin_note}'
            elif obj.status == ProductReport.Status.SELLER_RIGHT:
                title = 'Şikayetiniz Değerlendirildi'
                message = f'"{obj.product.name}" ürünü hakkındaki şikayetiniz incelendi. Satıcı haklı bulundu. {obj.admin_note}'
            elif obj.status == ProductReport.Status.CLOSED:
                title = 'Şikayetiniz Kapatıldı'
                message = f'"{obj.product.name}" ürünü hakkındaki şikayetiniz kapatıldı. {obj.admin_note}'
            else:
                title = None
            
            if title:
                Notification.objects.create(
                    user=obj.reporter,
                    notification_type=Notification.Type.DISPUTE,
                    title=title,
                    message=message,
                    link='/mesajlar/sikayetlerim/'
                )
        
        super().save_model(request, obj, form, change)
    
    @admin.action(description='Seçilenleri "Kullanıcı Haklı" olarak işaretle')
    def mark_user_right(self, request, queryset):
        for report in queryset.filter(status=ProductReport.Status.PENDING):
            report.status = ProductReport.Status.USER_RIGHT
            report.reviewed_by = request.user
            report.reviewed_at = timezone.now()
            report.save()
            
            Notification.objects.create(
                user=report.reporter,
                notification_type=Notification.Type.DISPUTE,
                title='Şikayetiniz Haklı Bulundu',
                message=f'"{report.product.name}" ürünü hakkındaki şikayetiniz incelendi ve haklı bulundunuz.',
                link='/mesajlar/sikayetlerim/'
            )
        self.message_user(request, f'{queryset.count()} şikayet güncellendi.')
    
    @admin.action(description='Seçilenleri "Satıcı Haklı" olarak işaretle')
    def mark_seller_right(self, request, queryset):
        for report in queryset.filter(status=ProductReport.Status.PENDING):
            report.status = ProductReport.Status.SELLER_RIGHT
            report.reviewed_by = request.user
            report.reviewed_at = timezone.now()
            report.save()
            
            Notification.objects.create(
                user=report.reporter,
                notification_type=Notification.Type.DISPUTE,
                title='Şikayetiniz Değerlendirildi',
                message=f'"{report.product.name}" ürünü hakkındaki şikayetiniz incelendi. Satıcı haklı bulundu.',
                link='/mesajlar/sikayetlerim/'
            )
        self.message_user(request, f'{queryset.count()} şikayet güncellendi.')
    
    @admin.action(description='Seçilenleri kapat')
    def close_report(self, request, queryset):
        count = queryset.update(
            status=ProductReport.Status.CLOSED,
            reviewed_by=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, f'{count} şikayet kapatıldı.')

from django.contrib import admin
from .models import Settings
from accounts.models import User, SellerApplication, Notification
from products.models import ProductReport
from stores.models import Store
from orders.models import Order, ReturnRequest, Dispute

# Admin site customization
admin.site.site_header = "TechShop Yönetim Paneli"
admin.site.site_title = "TechShop Admin"
admin.site.index_title = "Yönetim Paneli"


@admin.register(Settings)
class SettingsAdmin(admin.ModelAdmin):
    list_display = ['iban', 'first_name', 'last_name']
    fieldsets = (
        ('Site Ayarları', {
            'fields': ('first_name', 'last_name', 'iban')
        }),
    )


# For backward compatibility, create alias
from django.contrib.admin import site as custom_admin_site

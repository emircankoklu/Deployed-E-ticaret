from django.contrib import admin
from .models import Store
from accounts.models import Notification


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
	list_display = ('name', 'owner', 'status', 'is_risky', 'rating')
	list_filter = ('status', 'is_risky')
	search_fields = ('name', 'owner__username', 'owner__email')
	actions = ['suspend_stores', 'activate_stores', 'mark_under_review']

	def suspend_stores(self, request, queryset):
		for store in queryset:
			store.suspend('Askıya alma (admin paneli)')
			Notification.objects.create(
				user=store.owner,
				notification_type=Notification.Type.WARNING,
				title='Mağazanız Askıya Alındı',
				message='Mağazanız admin tarafından askıya alındı.',
				link='/magaza/yonetim/'
			)
		self.message_user(request, f"{queryset.count()} mağaza askıya alındı.")
	suspend_stores.short_description = 'Seçili mağazaları askıya al'

	def activate_stores(self, request, queryset):
		for store in queryset:
			store.activate()
			Notification.objects.create(
				user=store.owner,
				notification_type=Notification.Type.SUCCESS,
				title='Mağazanız Aktifleştirildi',
				message='Mağazanız admin tarafından tekrar aktifleştirildi.',
				link='/magaza/yonetim/'
			)
		self.message_user(request, f"{queryset.count()} mağaza aktifleştirildi.")
	activate_stores.short_description = 'Seçili mağazaları aktifleştir'

	def mark_under_review(self, request, queryset):
		for store in queryset:
			store.set_under_review('İnceleme (admin paneli)')
		self.message_user(request, f"{queryset.count()} mağaza incelemeye alındı.")
	mark_under_review.short_description = 'Seçili mağazaları incelemeye al'

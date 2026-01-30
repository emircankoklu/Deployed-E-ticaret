from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from .models import User, SellerApplication, Notification


@admin.register(SellerApplication)
class SellerApplicationAdmin(admin.ModelAdmin):
	list_display = ('user', 'company_name', 'status', 'reviewed_by', 'reviewed_at', 'created_at')
	list_filter = ('status',)
	search_fields = ('user__username', 'company_name', 'tax_number')
	actions = ['approve_applications', 'reject_applications']

	def approve_applications(self, request, queryset):
		created = 0
		for app in queryset:
			if app.status != app.Status.APPROVED:
				app.approve(request.user, note='Onaylandı (admin paneli)')
				Notification.objects.create(
					user=app.user,
					notification_type=Notification.Type.SUCCESS,
					title='Satıcı Başvurunuz Onaylandı',
					message='Satıcı hesabınız onaylandı ve mağazanız oluşturuldu.',
					link='/magaza/yonetim/'
				)
				created += 1
		self.message_user(request, f"{created} başvuru onaylandı.")
	approve_applications.short_description = 'Seçili başvuruları onayla'

	def reject_applications(self, request, queryset):
		rejected = 0
		for app in queryset:
			if app.status != app.Status.REJECTED:
				app.reject(request.user, note='Reddedildi (admin paneli)')
				Notification.objects.create(
					user=app.user,
					notification_type=Notification.Type.WARNING,
					title='Satıcı Başvurunuz Reddedildi',
					message='Satıcı başvurunuz reddedildi. Lütfen bilgi için admin ile iletişime geçin.',
				)
				rejected += 1
		self.message_user(request, f"{rejected} başvuru reddedildi.")
	reject_applications.short_description = 'Seçili başvuruları reddet'


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
	fieldsets = DjangoUserAdmin.fieldsets + (
		('Ek Alanlar', {'fields': ('role', 'phone', 'address', 'city', 'avatar', 'is_risky', 'is_banned')}),
	)
	list_display = ('username', 'email', 'role', 'is_staff', 'is_active', 'is_risky', 'is_banned')
	list_filter = ('role', 'is_staff', 'is_active', 'is_risky', 'is_banned')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
	list_display = ('user', 'title', 'notification_type', 'is_read', 'created_at')
	list_filter = ('notification_type', 'is_read')
	search_fields = ('user__username', 'title')

from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('giris/', views.login_view, name='login'),
    path('kayit/', views.register_view, name='register'),
    path('cikis/', views.logout_view, name='logout'),
    path('profil/', views.profile_view, name='profile'),
    path('profil/duzenle/', views.profile_edit_view, name='profile_edit'),
    path('satici-basvuru/', views.seller_application_view, name='seller_application'),
    path('bildirimler/', views.notifications_view, name='notifications'),
    path('bildirim/<int:pk>/oku/', views.mark_notification_read, name='mark_notification_read'),
]

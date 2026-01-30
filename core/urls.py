from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    
    # Static pages
    path('hakkimizda/', views.about, name='about'),
    path('kullanim-kosullari/', views.terms, name='terms'),
    path('gizlilik-politikasi/', views.privacy, name='privacy'),
    path('iletisim/', views.contact, name='contact'),
    
    # Order tracking
    path('siparis-takip/', views.order_tracking, name='order_tracking'),
    
    # Admin panel - now at /admin/
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/saticilar/', views.admin_sellers, name='admin_sellers'),
    path('admin/satici/<int:pk>/', views.admin_seller_detail, name='admin_seller_detail'),
    path('admin/satici/<int:pk>/askiya-al/', views.admin_suspend_seller, name='admin_suspend_seller'),
    path('admin/satici/<int:pk>/aktifle/', views.admin_activate_seller, name='admin_activate_seller'),
    path('admin/basvurular/', views.admin_applications, name='admin_applications'),
    path('admin/basvuru/<int:pk>/', views.admin_application_detail, name='admin_application_detail'),
    path('admin/anlaşmazliklar/', views.admin_disputes, name='admin_disputes'),
    path('admin/anlaşmazlik/<int:pk>/', views.admin_dispute_detail, name='admin_dispute_detail'),
    path('admin/raporlar/', views.admin_reports, name='admin_reports'),
    path('admin/sikayetler/', views.admin_product_reports, name='admin_product_reports'),
    path('admin/sikayet/<int:pk>/', views.admin_product_report_detail, name='admin_product_report_detail'),
    path('admin/kuponlar/', views.admin_coupons, name='admin_coupons'),
    path('admin/kupon/ekle/', views.admin_coupon_create, name='admin_coupon_create'),
    path('admin/kategoriler/', views.admin_categories, name='admin_categories'),
    path('admin/urunler/', views.admin_products, name='admin_products'),
    path('admin/urun/<int:pk>/duzenle/', views.admin_product_edit, name='admin_product_edit'),
    path('admin/yorumlar/', views.admin_reviews, name='admin_reviews'),
    path('admin/riskli-kullanicilar/', views.admin_risky_users, name='admin_risky_users'),
]

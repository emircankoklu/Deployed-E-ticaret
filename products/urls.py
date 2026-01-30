from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('kategori/<slug:slug>/', views.category_products, name='category'),
    path('ara/', views.product_search, name='search'),
    path('favorilerim/', views.favorites_list, name='favorites'),
    path('favori/ekle/<int:product_id>/', views.favorite_add, name='favorite_add'),
    path('favori/sil/<int:product_id>/', views.favorite_remove, name='favorite_remove'),
    path('<slug:slug>/', views.product_detail, name='product_detail'),
    path('<slug:slug>/sikayet/', views.product_report, name='product_report'),
    
    # Seller product management
    path('yonetim/', views.seller_product_list, name='seller_products'),
    path('yonetim/ekle/', views.seller_product_create, name='seller_product_add'),
    path('yonetim/<int:pk>/duzenle/', views.seller_product_edit, name='seller_product_edit'),
    path('yonetim/<int:pk>/sil/', views.seller_product_delete, name='seller_product_delete'),
    
    # Campaigns
    path('kampanyalar/', views.campaign_list, name='seller_campaigns'),
    path('kampanya/olustur/', views.campaign_create, name='seller_campaign_add'),
    path('kampanya/<int:pk>/duzenle/', views.campaign_edit, name='seller_campaign_edit'),
    path('kampanya/<int:pk>/sil/', views.campaign_delete, name='seller_campaign_delete'),
]

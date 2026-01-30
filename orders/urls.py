from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Cart
    path('sepet/', views.cart_view, name='cart'),
    path('sepet/ekle/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('sepet/guncelle/<int:product_id>/', views.cart_update, name='cart_update'),
    path('sepet/sil/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('sepet/kupon/', views.apply_coupon, name='apply_coupon'),
    path('sepet/temizle/', views.cart_clear, name='cart_clear'),
    path('sepet/kaldir/<int:product_id>/', views.cart_remove, name='remove_from_cart'),  # New URL pattern
    
    # Checkout
    path('odeme/', views.checkout, name='checkout'),
    path('odeme/onayla/', views.checkout_confirm, name='checkout_confirm'),
    path('odeme/basarili/<str:order_number>/', views.checkout_success, name='checkout_success'),
    
    # Orders - Buyer
    path('', views.order_list, name='list'),
    path('<str:order_number>/', views.order_detail, name='detail'),
    path('<str:order_number>/iptal/', views.order_cancel, name='cancel'),
    
    # Returns
    path('iade/<int:item_id>/talep/', views.return_request, name='return_request'),
    path('iade/<int:pk>/', views.return_detail, name='return_detail'),
    path('iade/<int:pk>/anlaşmazlik/', views.open_dispute, name='open_dispute'),
    
    # Seller order management
    path('satici/siparisler/', views.seller_orders, name='seller_orders'),
    path('satici/siparis/<int:item_id>/', views.seller_order_item, name='seller_order_item'),
    path('satici/siparis/<int:item_id>/kargola/', views.seller_ship_item, name='seller_ship'),
    path('satici/iade/<int:pk>/', views.seller_return_detail, name='seller_return'),
    path('satici/iade/<int:pk>/onayla/', views.seller_return_approve, name='seller_return_approve'),
    path('satici/iade/<int:pk>/reddet/', views.seller_return_reject, name='seller_return_reject'),
]

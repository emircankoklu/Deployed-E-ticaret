from django.urls import path
from . import views

app_name = 'stores'

urlpatterns = [
    path('', views.store_list, name='store_list'),
    path('<slug:slug>/', views.store_detail, name='store_detail'),
    
    # Seller store management
    path('yonetim/', views.seller_dashboard, name='seller_dashboard'),
    path('yonetim/profil/', views.store_profile, name='profile'),
    path('yonetim/profil/duzenle/', views.store_edit, name='edit'),
    path('yonetim/istatistikler/', views.store_stats, name='stats'),
]

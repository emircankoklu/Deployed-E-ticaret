from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('ekle/<int:item_id>/', views.review_create, name='create'),
    path('<int:pk>/duzenle/', views.review_edit, name='edit'),
    path('<int:pk>/yanitla/', views.review_reply, name='reply'),
    path('<int:pk>/bildir/', views.review_report, name='report'),
]

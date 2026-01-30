from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.conversation_list, name='list'),
    path('sikayetlerim/', views.my_reports, name='my_reports'),
    path('<int:pk>/', views.conversation_detail, name='detail'),
    path('<int:pk>/gonder/', views.send_message, name='send'),
]

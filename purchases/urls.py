from django.urls import path
from .views import (
    PurchaseListView,
    PurchaseDetailView,
    PurchaseCreateView,
)

app_name = 'purchases'

urlpatterns = [
    path('', PurchaseListView.as_view(), name='purchase_list'),
    path('add/', PurchaseCreateView.as_view(), name='purchase_create'),
    path('<int:pk>/', PurchaseDetailView.as_view(), name='purchase_detail'),
]

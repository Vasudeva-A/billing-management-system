from django.urls import path
from .views import (
    SupplierListView,
    SupplierDetailView,
    SupplierCreateView,
    SupplierUpdateView,
    SupplierDeleteView,
)

app_name = 'suppliers'

urlpatterns = [
    path('', SupplierListView.as_view(), name='supplier_list'),
    path('add/', SupplierCreateView.as_view(), name='supplier_create'),
    path('<int:pk>/', SupplierDetailView.as_view(), name='supplier_detail'),
    path('<int:pk>/edit/', SupplierUpdateView.as_view(), name='supplier_update'),
    path('<int:pk>/delete/', SupplierDeleteView.as_view(), name='supplier_delete'),
]

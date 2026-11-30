from django.urls import path
from .views import (
    StockListView,
    StockTransactionListView,
    StockAdjustmentCreateView,
)

app_name = 'inventory'

urlpatterns = [
    path('', StockListView.as_view(), name='stock_list'),
    path('logs/', StockTransactionListView.as_view(), name='stock_transactions'),
    path('adjust/', StockAdjustmentCreateView.as_view(), name='stock_adjustment'),
]

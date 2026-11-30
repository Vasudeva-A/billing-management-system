from django.urls import path
from .views import (
    SalesReportView,
    StockValuationReportView,
    CustomerCreditReportView,
)

app_name = 'reports'

urlpatterns = [
    path('sales/', SalesReportView.as_view(), name='sales_report'),
    path('stock/', StockValuationReportView.as_view(), name='stock_report'),
    path('credit/', CustomerCreditReportView.as_view(), name='credit_report'),
]

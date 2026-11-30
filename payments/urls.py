from django.urls import path
from .views import (
    PendingPaymentListView,
    PaymentRecordCreateView,
    PaymentRecordListView,
    PaymentReceiptDetailView,
)

app_name = 'payments'

urlpatterns = [
    path('pending/', PendingPaymentListView.as_view(), name='pending_list'),
    path('record/', PaymentRecordCreateView.as_view(), name='record_payment'),
    path('history/', PaymentRecordListView.as_view(), name='payment_list'),
    path('receipt/<int:pk>/', PaymentReceiptDetailView.as_view(), name='receipt_detail'),
]

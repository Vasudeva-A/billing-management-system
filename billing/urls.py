from django.urls import path
from .views import (
    PosBillingView,
    InvoiceCreateView,
    InvoiceListView,
    InvoiceDetailView,
    InvoicePrintA4View,
    InvoicePrintThermalView,
    InvoicePdfDownloadView,
    InvoiceCancelView,
)

app_name = 'billing'

urlpatterns = [
    path('pos/', PosBillingView.as_view(), name='pos'),
    path('invoices/', InvoiceListView.as_view(), name='invoice_list'),
    path('invoices/create/', InvoiceCreateView.as_view(), name='invoice_create'),
    path('invoices/<int:pk>/', InvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoices/<int:pk>/print/a4/', InvoicePrintA4View.as_view(), name='invoice_print_a4'),
    path('invoices/<int:pk>/print/thermal/', InvoicePrintThermalView.as_view(), name='invoice_print_thermal'),
    path('invoices/<int:pk>/pdf/', InvoicePdfDownloadView.as_view(), name='invoice_pdf'),
    path('invoices/<int:pk>/cancel/', InvoiceCancelView.as_view(), name='invoice_cancel'),
]

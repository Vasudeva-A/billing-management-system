from django.views.generic import ListView, DetailView, CreateView
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Sum, Q
from decimal import Decimal

from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import PaymentRecord
from .forms import PaymentRecordForm
from billing.models import Invoice
from customers.models import Customer
from suppliers.models import Supplier


class PendingPaymentListView(AdminRequiredMixin, PageContextMixin, ListView):
    """
    Invoice-wise and Customer-wise pending credit balances (Credit monitor).
    """
    model = Invoice
    template_name = 'payments/pending_list.html'
    context_object_name = 'pending_invoices'
    paginate_by = 15
    page_title = "Customer Credit & Pending Balances"
    active_menu = "payments"

    def get_queryset(self):
        queryset = Invoice.objects.filter(
            is_cancelled=False,
            payment_status__in=['UNPAID', 'PARTIALLY_PAID']
        ).select_related('customer').order_by('-invoice_date')

        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(invoice_number__icontains=q) |
                Q(customer_name__icontains=q) |
                Q(customer_mobile__icontains=q)
            )

        customer_id = self.request.GET.get('customer')
        if customer_id:
            queryset = queryset.filter(customer_id=customer_id)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_pending = Invoice.objects.filter(
            is_cancelled=False,
            payment_status__in=['UNPAID', 'PARTIALLY_PAID']
        )
        total_pending = all_pending.aggregate(t=Sum('balance_amount'))['t'] or Decimal('0.00')

        # Customer-wise aggregation
        customers_with_dues = []
        for c in Customer.objects.filter(is_active=True):
            bal = c.pending_balance
            if bal > 0:
                customers_with_dues.append({
                    'customer': c,
                    'pending_balance': bal,
                })
        customers_with_dues.sort(key=lambda x: x['pending_balance'], reverse=True)

        context.update({
            'total_pending_balance': total_pending,
            'pending_bills_count': all_pending.count(),
            'customers_with_dues': customers_with_dues,
            'all_customers': Customer.objects.filter(is_active=True).order_by('name'),
            'search_q': self.request.GET.get('q', ''),
            'selected_customer': self.request.GET.get('customer', ''),
        })
        return context


class PaymentRecordCreateView(AdminRequiredMixin, PageContextMixin, CreateView):
    """
    Record payment vouchers from customers (settling bills) or to suppliers.
    """
    model = PaymentRecord
    form_class = PaymentRecordForm
    template_name = 'payments/payment_form.html'
    success_url = reverse_lazy('payments:pending_list')
    page_title = "Record Payment Transaction"
    active_menu = "payments"

    def get_initial(self):
        initial = super().get_initial()
        invoice_id = self.request.GET.get('invoice_id')
        customer_id = self.request.GET.get('customer_id')
        supplier_id = self.request.GET.get('supplier_id')

        if invoice_id:
            inv = get_object_or_404(Invoice, id=invoice_id)
            initial['invoice'] = inv
            initial['customer'] = inv.customer
            initial['amount'] = inv.balance_amount
            initial['transaction_type'] = 'CUSTOMER_INWARD'
        elif customer_id:
            c = get_object_or_404(Customer, id=customer_id)
            initial['customer'] = c
            initial['amount'] = c.pending_balance
            initial['transaction_type'] = 'CUSTOMER_INWARD'
        elif supplier_id:
            s = get_object_or_404(Supplier, id=supplier_id)
            initial['supplier'] = s
            initial['amount'] = s.outstanding_balance
            initial['transaction_type'] = 'SUPPLIER_OUTWARD'

        return initial

    def form_valid(self, form):
        payment = form.save(commit=False)
        payment.recorded_by = self.request.user
        payment.save()

        party = payment.customer.name if payment.customer else (payment.supplier.name if payment.supplier else 'Party')
        messages.success(
            self.request,
            f"Payment voucher #{payment.receipt_number} of ₹{payment.amount:.2f} successfully recorded for {party}!"
        )
        return redirect('payments:receipt_detail', pk=payment.id)


class PaymentRecordListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = PaymentRecord
    template_name = 'payments/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 20
    page_title = "Payment Receipts & Disbursements"
    active_menu = "payments"

    def get_queryset(self):
        queryset = PaymentRecord.objects.select_related('customer', 'supplier', 'invoice', 'recorded_by').all()
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(receipt_number__icontains=q) |
                Q(customer__name__icontains=q) |
                Q(supplier__name__icontains=q) |
                Q(transaction_reference__icontains=q)
            )

        p_type = self.request.GET.get('type')
        if p_type:
            queryset = queryset.filter(transaction_type=p_type)

        return queryset.order_by('-payment_date', '-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_rec = PaymentRecord.objects.all()
        total_inward = all_rec.filter(transaction_type='CUSTOMER_INWARD').aggregate(s=Sum('amount'))['s'] or Decimal('0.00')
        total_outward = all_rec.filter(transaction_type='SUPPLIER_OUTWARD').aggregate(s=Sum('amount'))['s'] or Decimal('0.00')

        context.update({
            'search_q': self.request.GET.get('q', ''),
            'selected_type': self.request.GET.get('type', ''),
            'total_inward': total_inward,
            'total_outward': total_outward,
        })
        return context


class PaymentReceiptDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = PaymentRecord
    template_name = 'payments/receipt_detail.html'
    context_object_name = 'payment'
    page_title = "Payment Receipt Voucher"
    active_menu = "payments"

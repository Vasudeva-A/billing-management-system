from django.views.generic import ListView, DetailView, View, TemplateView
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import Q, Sum
from decimal import Decimal
import json

from core.mixins import AdminRequiredMixin, PageContextMixin
from core.models import ShopSetting
from .models import Invoice, InvoiceItem
from products.models import Product
from categories.models import Category
from customers.models import Customer
from .services import process_pos_sale, cancel_invoice
from .pdf_generator import generate_invoice_pdf


class PosBillingView(AdminRequiredMixin, PageContextMixin, View):
    """
    Fast POS (Point of Sale) Billing Interface.
    Specially crafted for electrical & electronics retail and wholesale counters.
    Supports dynamic decimal cut-to-length calculations (wires, cables, pipes).
    """
    page_title = "Point of Sale (POS) Billing"
    active_menu = "pos"
    template_name = 'billing/pos.html'

    def get(self, request, *args, **kwargs):
        products = Product.objects.filter(is_active=True).select_related('category').order_by('name')
        categories = Category.objects.filter(is_active=True).order_by('name')
        customers = Customer.objects.filter(is_active=True).order_by('name')

        # Prepare products serialized safely for frontend JavaScript live search & instant cart addition
        products_payload = []
        for p in products:
            products_payload.append({
                'id': p.id,
                'name': p.name,
                'code': p.product_id,
                'sku': p.sku or '',
                'category_id': p.category.id,
                'category_name': p.category.name,
                'unit': p.unit,
                'retail_price': float(p.retail_price),
                'wholesale_price': float(p.wholesale_price),
                'stock': float(p.available_quantity),
                'gst_percentage': float(p.gst_percentage),
                'is_cut_to_length': p.is_cut_to_length,
                'image': p.product_image.url if p.product_image else '',
            })

        # Preselected customer if directed from customer profile
        preselected_customer_id = request.GET.get('customer_id', '')

        context = {
            'page_title': self.page_title,
            'active_menu': self.active_menu,
            'products': products,
            'categories': categories,
            'customers': customers,
            'products_json': json.dumps(products_payload),
            'preselected_customer_id': preselected_customer_id,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        try:
            invoice = process_pos_sale(request.user, request.POST)
            messages.success(
                request,
                f"Invoice #{invoice.invoice_number} created successfully for {invoice.customer_name}! "
                f"Total: ₹{invoice.final_amount:.2f}."
            )
            return redirect('billing:invoice_detail', pk=invoice.id)
        except Exception as e:
            messages.error(request, f"Billing Error: {str(e)}")
            return redirect('billing:pos')


class InvoiceCreateView(AdminRequiredMixin, PageContextMixin, View):
    """
    Standard Tax Invoice Creation Interface.
    Full-page structured invoice creator with row-by-row line items,
    customer details, cut-to-length decimal measurements, and payment recording.
    """
    page_title = "Create Sales Invoice"
    active_menu = "invoices"
    template_name = 'billing/invoice_form.html'

    def get(self, request, *args, **kwargs):
        products = Product.objects.filter(is_active=True).select_related('category').order_by('name')
        customers = Customer.objects.filter(is_active=True).order_by('name')

        products_payload = []
        for p in products:
            products_payload.append({
                'id': p.id,
                'name': p.name,
                'code': p.product_id,
                'sku': p.sku or '',
                'unit': p.unit,
                'retail_price': float(p.retail_price),
                'wholesale_price': float(p.wholesale_price),
                'stock': float(p.available_quantity),
                'gst_percentage': float(p.gst_percentage),
                'is_cut_to_length': p.is_cut_to_length,
            })

        preselected_customer_id = request.GET.get('customer_id', '')

        context = {
            'page_title': self.page_title,
            'active_menu': self.active_menu,
            'products': products,
            'customers': customers,
            'products_json': json.dumps(products_payload),
            'preselected_customer_id': preselected_customer_id,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        try:
            invoice = process_pos_sale(request.user, request.POST)
            messages.success(
                request,
                f"Tax Invoice #{invoice.invoice_number} created successfully for {invoice.customer_name}! "
                f"Total: ₹{invoice.final_amount:.2f}."
            )
            return redirect('billing:invoice_detail', pk=invoice.id)
        except Exception as e:
            messages.error(request, f"Invoice Creation Error: {str(e)}")
            return redirect('billing:invoice_create')


class InvoiceListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Invoice
    template_name = 'billing/invoice_list.html'
    context_object_name = 'invoices'
    paginate_by = 15
    page_title = "Sales Invoices & Billing Records"
    active_menu = "invoices"

    def get_queryset(self):
        queryset = Invoice.objects.select_related('customer', 'created_by').all()

        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(invoice_number__icontains=q) |
                Q(customer_name__icontains=q) |
                Q(customer_mobile__icontains=q)
            )

        status = self.request.GET.get('status')
        if status in ['PAID', 'PARTIALLY_PAID', 'UNPAID']:
            queryset = queryset.filter(payment_status=status)

        start_date = self.request.GET.get('start_date')
        if start_date:
            queryset = queryset.filter(invoice_date__date__gte=start_date)

        end_date = self.request.GET.get('end_date')
        if end_date:
            queryset = queryset.filter(invoice_date__date__lte=end_date)

        return queryset.order_by('-invoice_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_inv = Invoice.objects.filter(is_cancelled=False)
        total_sales_sum = all_inv.aggregate(total=Sum('final_amount'))['total'] or Decimal('0.00')
        total_balance_sum = all_inv.aggregate(total=Sum('balance_amount'))['total'] or Decimal('0.00')

        get_params = self.request.GET.copy()
        if 'page' in get_params:
            get_params.pop('page')

        context.update({
            'search_q': self.request.GET.get('q', ''),
            'selected_status': self.request.GET.get('status', ''),
            'start_date': self.request.GET.get('start_date', ''),
            'end_date': self.request.GET.get('end_date', ''),
            'total_sales_sum': total_sales_sum,
            'total_balance_sum': total_balance_sum,
            'query_string': get_params.urlencode(),
        })
        return context


class InvoiceDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = Invoice
    template_name = 'billing/invoice_detail.html'
    context_object_name = 'invoice'
    page_title = "Invoice Details"
    active_menu = "invoices"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        invoice = self.get_object()
        context['items'] = invoice.items.all()
        context['payments'] = invoice.payment_records.order_by('-payment_date')
        return context


class InvoicePrintA4View(AdminRequiredMixin, DetailView):
    model = Invoice
    template_name = 'billing/invoice_print_a4.html'
    context_object_name = 'invoice'


class InvoicePrintThermalView(AdminRequiredMixin, DetailView):
    model = Invoice
    template_name = 'billing/invoice_print_thermal.html'
    context_object_name = 'invoice'


class InvoicePdfDownloadView(AdminRequiredMixin, View):
    def get(self, request, pk, *args, **kwargs):
        invoice = get_object_or_404(Invoice, pk=pk)
        pdf_bytes = generate_invoice_pdf(invoice)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        filename = f"Tax_Invoice_{invoice.invoice_number}.pdf"
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response


class InvoiceCancelView(AdminRequiredMixin, View):
    def post(self, request, pk, *args, **kwargs):
        invoice = get_object_or_404(Invoice, pk=pk)
        reason = request.POST.get('reason', 'Cancelled by Admin').strip() or 'Cancelled by Admin'
        try:
            cancel_invoice(invoice, request.user, reason)
            messages.success(request, f"Invoice #{invoice.invoice_number} has been cancelled and stock returned to inventory.")
        except Exception as e:
            messages.error(request, f"Cancellation failed: {str(e)}")
        return redirect('billing:invoice_detail', pk=invoice.id)

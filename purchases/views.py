from django.views.generic import ListView, DetailView, View
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum, Q
from decimal import Decimal
import json

from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import Purchase, PurchaseItem
from suppliers.models import Supplier
from products.models import Product
from .services import process_purchase_order


class PurchaseListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Purchase
    template_name = 'purchases/purchase_list.html'
    context_object_name = 'purchases'
    paginate_by = 15
    page_title = "Inward Purchases from Suppliers"
    active_menu = "purchases"

    def get_queryset(self):
        queryset = Purchase.objects.select_related('supplier', 'created_by').all()
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(purchase_number__icontains=q) |
                Q(supplier_bill_no__icontains=q) |
                Q(supplier__name__icontains=q)
            )

        status = self.request.GET.get('status')
        if status in ['PAID', 'PARTIALLY_PAID', 'UNPAID']:
            queryset = queryset.filter(payment_status=status)

        return queryset.order_by('-purchase_date', '-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_pur = Purchase.objects.all()
        total_inward_sum = all_pur.aggregate(t=Sum('total_amount'))['t'] or Decimal('0.00')
        total_balance_sum = all_pur.aggregate(t=Sum('balance_amount'))['t'] or Decimal('0.00')

        context.update({
            'search_q': self.request.GET.get('q', ''),
            'selected_status': self.request.GET.get('status', ''),
            'total_inward_sum': total_inward_sum,
            'total_balance_sum': total_balance_sum,
        })
        return context


class PurchaseDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = Purchase
    template_name = 'purchases/purchase_detail.html'
    context_object_name = 'purchase'
    page_title = "Inward Purchase Order"
    active_menu = "purchases"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        purchase = self.get_object()
        context['items'] = purchase.items.select_related('product').all()
        context['payments'] = purchase.payment_records.order_by('-payment_date')
        return context


class PurchaseCreateView(AdminRequiredMixin, PageContextMixin, View):
    page_title = "Record Inward Purchase"
    active_menu = "purchases"
    template_name = 'purchases/purchase_form.html'

    def get(self, request, *args, **kwargs):
        suppliers = Supplier.objects.filter(is_active=True).order_by('name')
        products = Product.objects.filter(is_active=True).order_by('name')

        products_json = []
        for p in products:
            products_json.append({
                'id': p.id,
                'name': p.name,
                'code': p.product_id,
                'unit': p.unit,
                'purchase_price': float(p.purchase_price),
                'gst_percentage': float(p.gst_percentage),
                'stock': float(p.available_quantity),
            })

        preselected_supplier = request.GET.get('supplier_id', '')
        preselected_product = request.GET.get('product_id', '')

        context = {
            'page_title': self.page_title,
            'active_menu': self.active_menu,
            'suppliers': suppliers,
            'products': products,
            'products_json': json.dumps(products_json),
            'preselected_supplier': preselected_supplier,
            'preselected_product': preselected_product,
        }
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        try:
            purchase = process_purchase_order(request.user, request.POST)
            messages.success(
                request,
                f"Purchase bill #{purchase.purchase_number} from {purchase.supplier.name} recorded! "
                f"Inventory stock increased successfully."
            )
            return redirect('purchases:purchase_detail', pk=purchase.id)
        except Exception as e:
            messages.error(request, f"Purchase Inward Error: {str(e)}")
            return redirect('purchases:purchase_create')

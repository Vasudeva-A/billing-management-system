from django.views.generic import ListView, FormView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum, F, Q
from decimal import Decimal

from core.mixins import AdminRequiredMixin, PageContextMixin
from products.models import Product
from categories.models import Category
from .models import StockTransaction, StockAdjustment
from .forms import StockAdjustmentForm


class StockListView(AdminRequiredMixin, PageContextMixin, ListView):
    """
    Live inventory status, stock valuation, and low/out-of-stock monitor.
    """
    model = Product
    template_name = 'inventory/stock_list.html'
    context_object_name = 'products'
    paginate_by = 20
    page_title = "Inventory Valuation & Stock Status"
    active_menu = "inventory"

    def get_queryset(self):
        queryset = Product.objects.select_related('category').filter(is_active=True)

        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) | Q(product_id__icontains=q) | Q(sku__icontains=q)
            )

        cat_id = self.request.GET.get('category')
        if cat_id:
            queryset = queryset.filter(category_id=cat_id)

        status_filter = self.request.GET.get('status')
        if status_filter == 'low':
            queryset = queryset.filter(available_quantity__lte=F('minimum_stock'), available_quantity__gt=0)
        elif status_filter == 'out':
            queryset = queryset.filter(available_quantity__lte=0)
        elif status_filter == 'healthy':
            queryset = queryset.filter(available_quantity__gt=F('minimum_stock'))

        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_prods = Product.objects.filter(is_active=True)
        
        # Calculate overall inventory financial valuation
        total_cost_val = sum(p.stock_valuation for p in all_prods if p.available_quantity > 0)
        total_retail_val = sum(p.retail_valuation for p in all_prods if p.available_quantity > 0)
        low_count = all_prods.filter(available_quantity__lte=F('minimum_stock'), available_quantity__gt=0).count()
        out_count = all_prods.filter(available_quantity__lte=0).count()

        context.update({
            'categories': Category.objects.filter(is_active=True).order_by('name'),
            'total_cost_valuation': total_cost_val,
            'total_retail_valuation': total_retail_val,
            'low_stock_count': low_count,
            'out_stock_count': out_count,
            'search_q': self.request.GET.get('q', ''),
            'selected_category': self.request.GET.get('category', ''),
            'selected_status': self.request.GET.get('status', ''),
        })
        return context


class StockTransactionListView(AdminRequiredMixin, PageContextMixin, ListView):
    """
    Immutable audit trail of all inventory inflows, outflows, and adjustments.
    """
    model = StockTransaction
    template_name = 'inventory/stock_transactions.html'
    context_object_name = 'transactions'
    paginate_by = 25
    page_title = "Inventory Movement Logs"
    active_menu = "inventory"

    def get_queryset(self):
        queryset = StockTransaction.objects.select_related('product', 'created_by').all()
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(product__name__icontains=q) |
                Q(product__product_id__icontains=q) |
                Q(reference_number__icontains=q)
            )

        tx_type = self.request.GET.get('type')
        if tx_type:
            queryset = queryset.filter(transaction_type=tx_type)

        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_q'] = self.request.GET.get('q', '')
        context['selected_type'] = self.request.GET.get('type', '')
        context['transaction_types'] = StockTransaction.TRANSACTION_TYPES
        return context


class StockAdjustmentCreateView(AdminRequiredMixin, PageContextMixin, FormView):
    """
    Execute manual stock adjustment with database transaction safety.
    """
    form_class = StockAdjustmentForm
    template_name = 'inventory/stock_adjustment_form.html'
    success_url = reverse_lazy('inventory:stock_list')
    page_title = "Manual Stock Adjustment"
    active_menu = "stock_adjustment"

    def form_valid(self, form):
        with transaction.atomic():
            product = form.cleaned_data['product']
            action = form.cleaned_data['action']
            qty = form.cleaned_data['quantity']
            reason = form.cleaned_data['reason_code']
            explanation = form.cleaned_data['explanation']

            stock_before = product.available_quantity

            if action == 'ADD':
                stock_after = stock_before + qty
                tx_type = 'ADJUSTMENT_ADD'
            else:
                stock_after = stock_before - qty
                tx_type = 'DAMAGE' if reason == 'DAMAGED' else 'ADJUSTMENT_SUB'

            # Save adjustment record
            adjustment = form.save(commit=False)
            adjustment.adjusted_by = self.request.user
            adjustment.save()

            # Update product stock
            product.available_quantity = stock_after
            product.save()

            # Record audit transaction log
            StockTransaction.objects.create(
                product=product,
                transaction_type=tx_type,
                quantity=qty,
                stock_before=stock_before,
                stock_after=stock_after,
                reference_number=f"ADJ-{adjustment.id}",
                notes=f"[{adjustment.get_reason_code_display()}] {explanation}",
                created_by=self.request.user
            )

        messages.success(
            self.request,
            f"Stock adjustment successfully applied! '{product.name}' stock is now {product.available_quantity} {product.unit}."
        )
        return super().form_valid(form)

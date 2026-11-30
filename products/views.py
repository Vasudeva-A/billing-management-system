from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, F
from decimal import Decimal

from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import Product
from .forms import ProductForm
from categories.models import Category
from inventory.models import StockTransaction


class ProductListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Product
    template_name = 'products/product_list.html'
    context_object_name = 'products'
    paginate_by = 15
    page_title = "Product Catalog & Inventory"
    active_menu = "products"

    def get_queryset(self):
        queryset = Product.objects.select_related('category').all()

        # Search Query: Name, SKU, Product ID, Brand
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) |
                Q(sku__icontains=q) |
                Q(product_id__icontains=q) |
                Q(brand__icontains=q)
            )

        # Filter by Category
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)

        # Filter by Stock Status
        stock_status = self.request.GET.get('stock_status')
        if stock_status == 'low':
            queryset = queryset.filter(
                available_quantity__lte=F('minimum_stock'),
                available_quantity__gt=0
            )
        elif stock_status == 'out':
            queryset = queryset.filter(available_quantity__lte=0)
        elif stock_status == 'in_stock':
            queryset = queryset.filter(available_quantity__gt=F('minimum_stock'))

        # Sorting
        sort_by = self.request.GET.get('sort', 'name_asc')
        if sort_by == 'name_desc':
            queryset = queryset.order_by('-name')
        elif sort_by == 'price_asc':
            queryset = queryset.order_by('retail_price')
        elif sort_by == 'price_desc':
            queryset = queryset.order_by('-retail_price')
        elif sort_by == 'stock_asc':
            queryset = queryset.order_by('available_quantity')
        elif sort_by == 'stock_desc':
            queryset = queryset.order_by('-available_quantity')
        elif sort_by == 'date_desc':
            queryset = queryset.order_by('-created_at')
        else:
            queryset = queryset.order_by('name')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.filter(is_active=True).order_by('name')
        context['current_search'] = self.request.GET.get('q', '')
        context['current_category'] = self.request.GET.get('category', '')
        context['current_stock_status'] = self.request.GET.get('stock_status', '')
        context['current_sort'] = self.request.GET.get('sort', 'name_asc')

        # Pass preserved query string for pagination links
        get_params = self.request.GET.copy()
        if 'page' in get_params:
            get_params.pop('page')
        context['query_string'] = get_params.urlencode()
        return context


class ProductDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = Product
    template_name = 'products/product_detail.html'
    context_object_name = 'product'
    page_title = "Product Specifications"
    active_menu = "products"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.get_object()
        context['recent_transactions'] = product.stock_transactions.select_related('created_by')[:10]
        context['recent_sales'] = product.invoice_items.select_related('invoice')[:10]
        return context


class ProductCreateView(AdminRequiredMixin, PageContextMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'
    success_url = reverse_lazy('products:product_list')
    page_title = "Add New Product"
    active_menu = "products"

    def form_valid(self, form):
        product = form.save()
        initial_qty = product.available_quantity
        if initial_qty > Decimal('0.00'):
            # Record initial stock entry
            StockTransaction.objects.create(
                product=product,
                transaction_type='ADJUSTMENT_ADD',
                quantity=initial_qty,
                stock_before=Decimal('0.00'),
                stock_after=initial_qty,
                reference_number='INITIAL-STOCK',
                notes='Initial opening stock recorded at product creation.',
                created_by=self.request.user
            )

        messages.success(
            self.request,
            f"Product '{product.name}' ({product.product_id}) added successfully with {initial_qty} {product.unit}!"
        )
        return super().form_valid(form)


class ProductUpdateView(AdminRequiredMixin, PageContextMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = 'products/product_form.html'
    page_title = "Edit Product"
    active_menu = "products"

    def get_success_url(self):
        return reverse_lazy('products:product_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, f"Product '{form.instance.name}' updated successfully!")
        return super().form_valid(form)


class ProductDeleteView(AdminRequiredMixin, PageContextMixin, DeleteView):
    model = Product
    template_name = 'products/product_confirm_delete.html'
    success_url = reverse_lazy('products:product_list')
    page_title = "Delete Product"
    active_menu = "products"

    def form_valid(self, form):
        product = self.get_object()
        # Protect if used in invoices
        if product.invoice_items.exists():
            messages.error(
                self.request,
                f"Cannot delete '{product.name}' because it exists on past invoices. "
                f"To hide it from future billing, please deactivate it instead."
            )
            return self.render_to_response(self.get_context_data(object=product))

        messages.success(self.request, f"Product '{product.name}' has been deleted.")
        return super().form_valid(form)

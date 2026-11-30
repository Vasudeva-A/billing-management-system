from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Count, Q
from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import Category
from .forms import CategoryForm


class CategoryListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Category
    template_name = 'categories/category_list.html'
    context_object_name = 'categories'
    paginate_by = 12
    page_title = "Product Categories"
    active_menu = "categories"

    def get_queryset(self):
        queryset = Category.objects.annotate(
            active_products_count=Count('products', filter=Q(products__is_active=True))
        ).order_by('name')
        search_query = self.request.GET.get('q', '').strip()
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) | Q(description__icontains=search_query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        return context


class CategoryCreateView(AdminRequiredMixin, PageContextMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = 'categories/category_form.html'
    success_url = reverse_lazy('categories:category_list')
    page_title = "Add Product Category"
    active_menu = "categories"

    def form_valid(self, form):
        messages.success(self.request, f"Category '{form.instance.name}' created successfully!")
        return super().form_valid(form)


class CategoryUpdateView(AdminRequiredMixin, PageContextMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = 'categories/category_form.html'
    success_url = reverse_lazy('categories:category_list')
    page_title = "Edit Category"
    active_menu = "categories"

    def form_valid(self, form):
        messages.success(self.request, f"Category '{form.instance.name}' updated successfully!")
        return super().form_valid(form)


class CategoryDeleteView(AdminRequiredMixin, PageContextMixin, DeleteView):
    model = Category
    template_name = 'categories/category_confirm_delete.html'
    success_url = reverse_lazy('categories:category_list')
    page_title = "Delete Category"
    active_menu = "categories"

    def form_valid(self, form):
        category = self.get_object()
        if category.products.exists():
            messages.error(
                self.request,
                f"Cannot delete '{category.name}' because it contains {category.products.count()} linked products. "
                f"Deactivate it instead or reassign the products first."
            )
            return self.render_to_response(self.get_context_data(object=category))
        messages.success(self.request, f"Category '{category.name}' deleted successfully.")
        return super().form_valid(form)

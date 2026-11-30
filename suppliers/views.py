from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q

from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import Supplier
from .forms import SupplierForm


class SupplierListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Supplier
    template_name = 'suppliers/supplier_list.html'
    context_object_name = 'suppliers'
    paginate_by = 15
    page_title = "Suppliers & Distributors"
    active_menu = "suppliers"

    def get_queryset(self):
        queryset = Supplier.objects.all()
        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) |
                Q(contact_person__icontains=q) |
                Q(mobile__icontains=q) |
                Q(gstin__icontains=q)
            )
        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_suppliers = Supplier.objects.filter(is_active=True)
        total_payable = sum(s.outstanding_balance for s in all_suppliers)

        context.update({
            'search_q': self.request.GET.get('q', ''),
            'total_suppliers_count': all_suppliers.count(),
            'total_payable_balance': total_payable,
        })
        return context


class SupplierDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = Supplier
    template_name = 'suppliers/supplier_detail.html'
    context_object_name = 'supplier'
    page_title = "Supplier Account Details"
    active_menu = "suppliers"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        supplier = self.get_object()
        context['purchases'] = supplier.purchases.order_by('-purchase_date')[:15]
        context['payments'] = supplier.payments.order_by('-payment_date')[:15]
        return context


class SupplierCreateView(AdminRequiredMixin, PageContextMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'suppliers/supplier_form.html'
    success_url = reverse_lazy('suppliers:supplier_list')
    page_title = "Add Supplier"
    active_menu = "suppliers"

    def form_valid(self, form):
        supplier = form.save()
        messages.success(self.request, f"Supplier '{supplier.name}' registered successfully!")
        return super().form_valid(form)


class SupplierUpdateView(AdminRequiredMixin, PageContextMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = 'suppliers/supplier_form.html'
    page_title = "Edit Supplier Profile"
    active_menu = "suppliers"

    def get_success_url(self):
        return reverse_lazy('suppliers:supplier_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, f"Supplier '{form.instance.name}' updated successfully!")
        return super().form_valid(form)


class SupplierDeleteView(AdminRequiredMixin, PageContextMixin, DeleteView):
    model = Supplier
    template_name = 'suppliers/supplier_confirm_delete.html'
    success_url = reverse_lazy('suppliers:supplier_list')
    page_title = "Delete Supplier"
    active_menu = "suppliers"

    def form_valid(self, form):
        supplier = self.get_object()
        if supplier.purchases.exists():
            messages.error(
                self.request,
                f"Cannot delete supplier '{supplier.name}' because inward purchase records exist. "
                f"Deactivate the supplier account instead."
            )
            return self.render_to_response(self.get_context_data(object=supplier))
        messages.success(self.request, f"Supplier '{supplier.name}' deleted.")
        return super().form_valid(form)

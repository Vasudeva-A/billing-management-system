from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, Sum
from decimal import Decimal

from core.mixins import AdminRequiredMixin, PageContextMixin
from .models import Customer
from .forms import CustomerForm


class CustomerListView(AdminRequiredMixin, PageContextMixin, ListView):
    model = Customer
    template_name = 'customers/customer_list.html'
    context_object_name = 'customers'
    paginate_by = 15
    page_title = "Customer Accounts & Credit Details"
    active_menu = "customers"

    def get_queryset(self):
        queryset = Customer.objects.all()

        q = self.request.GET.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(name__icontains=q) |
                Q(mobile__icontains=q) |
                Q(company_name__icontains=q) |
                Q(contact_person__icontains=q)
            )

        c_type = self.request.GET.get('type')
        if c_type in ['RETAIL', 'WHOLESALE']:
            queryset = queryset.filter(customer_type=c_type)

        balance_filter = self.request.GET.get('balance')
        if balance_filter == 'pending':
            # Customers with pending balance
            queryset = [c for c in queryset if c.pending_balance > 0]
            return queryset

        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_customers = Customer.objects.filter(is_active=True)
        total_credit_outstanding = sum(c.pending_balance for c in all_customers)

        context.update({
            'search_q': self.request.GET.get('q', ''),
            'selected_type': self.request.GET.get('type', ''),
            'selected_balance': self.request.GET.get('balance', ''),
            'total_customers_count': all_customers.count(),
            'wholesale_count': all_customers.filter(customer_type='WHOLESALE').count(),
            'retail_count': all_customers.filter(customer_type='RETAIL').count(),
            'total_credit_outstanding': total_credit_outstanding,
        })
        return context


class CustomerDetailView(AdminRequiredMixin, PageContextMixin, DetailView):
    model = Customer
    template_name = 'customers/customer_detail.html'
    context_object_name = 'customer'
    page_title = "Customer Profile"
    active_menu = "customers"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = self.get_object()
        context['invoices'] = customer.invoices.order_by('-invoice_date')[:15]
        context['payments'] = customer.payments.order_by('-payment_date')[:15]
        return context


class CustomerCreateView(AdminRequiredMixin, PageContextMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/customer_form.html'
    success_url = reverse_lazy('customers:customer_list')
    page_title = "Register New Customer"
    active_menu = "customers"

    def form_valid(self, form):
        customer = form.save()
        messages.success(self.request, f"Customer '{customer.name}' registered successfully!")
        return super().form_valid(form)


class CustomerUpdateView(AdminRequiredMixin, PageContextMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'customers/customer_form.html'
    page_title = "Edit Customer Profile"
    active_menu = "customers"

    def get_success_url(self):
        return reverse_lazy('customers:customer_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, f"Customer '{form.instance.name}' updated successfully!")
        return super().form_valid(form)


class CustomerDeleteView(AdminRequiredMixin, PageContextMixin, DeleteView):
    model = Customer
    template_name = 'customers/customer_confirm_delete.html'
    success_url = reverse_lazy('customers:customer_list')
    page_title = "Delete Customer"
    active_menu = "customers"

    def form_valid(self, form):
        customer = self.get_object()
        if customer.invoices.exists():
            messages.error(
                self.request,
                f"Cannot delete customer '{customer.name}' because historical billing invoices exist. "
                f"Deactivate the customer account instead."
            )
            return self.render_to_response(self.get_context_data(object=customer))
        messages.success(self.request, f"Customer '{customer.name}' deleted.")
        return super().form_valid(form)

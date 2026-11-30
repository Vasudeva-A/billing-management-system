from django import forms
from decimal import Decimal
from .models import PaymentRecord
from customers.models import Customer
from suppliers.models import Supplier
from billing.models import Invoice


class PaymentRecordForm(forms.ModelForm):
    class Meta:
        model = PaymentRecord
        fields = [
            'transaction_type', 'customer', 'supplier', 'invoice',
            'amount', 'payment_date', 'payment_method',
            'transaction_reference', 'notes'
        ]
        widgets = {
            'transaction_type': forms.Select(attrs={'class': 'form-select', 'id': 'transTypeSelect'}),
            'customer': forms.Select(attrs={'class': 'form-select', 'id': 'paymentCustomerSelect'}),
            'supplier': forms.Select(attrs={'class': 'form-select', 'id': 'paymentSupplierSelect'}),
            'invoice': forms.Select(attrs={'class': 'form-select', 'id': 'paymentInvoiceSelect'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control form-control-lg fw-bold', 'step': '0.01', 'placeholder': '0.00'}),
            'payment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'transaction_reference': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UPI UTR / Bank Ref / Cheque No.'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Payment notes / memorandum...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True).order_by('name')
        self.fields['supplier'].queryset = Supplier.objects.filter(is_active=True).order_by('name')
        self.fields['invoice'].queryset = Invoice.objects.filter(
            is_cancelled=False,
            payment_status__in=['UNPAID', 'PARTIALLY_PAID']
        ).order_by('-invoice_date')

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if not amount or amount <= Decimal('0.00'):
            raise forms.ValidationError("Payment amount must be greater than zero.")
        return amount

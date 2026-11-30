from django import forms
from .models import Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = [
            'customer_type', 'name', 'company_name', 'contact_person',
            'mobile', 'email', 'gstin', 'credit_limit', 'address',
            'notes', 'is_active'
        ]
        widgets = {
            'customer_type': forms.Select(attrs={'class': 'form-select', 'id': 'customerTypeSelect'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Customer or Business Name'}),
            'company_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company / Firm Name (for Wholesale)'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Person Name'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit mobile number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'customer@example.com'}),
            'gstin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 19AAAAA0000A1Z5'}),
            'credit_limit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Delivery / Billing Address'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Credit terms, payment reminders...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'customerActiveCheck'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['is_active'].initial = True

from django import forms
from .models import Supplier


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            'name', 'contact_person', 'mobile', 'email',
            'gstin', 'address', 'bank_details', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Supplier Company / Distributor Name'}),
            'contact_person': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sales Rep / Manager Name'}),
            'mobile': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10-digit phone number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'supplier@domain.com'}),
            'gstin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 19AAAAA0000A1Z5'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Depot / Factory / Billing Address'}),
            'bank_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Bank A/c No., IFSC Code, Branch or UPI ID'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'supplierActiveCheck'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields['is_active'].initial = True

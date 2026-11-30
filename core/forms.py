from django import forms
from .models import ShopSetting


class ShopSettingForm(forms.ModelForm):
    class Meta:
        model = ShopSetting
        fields = [
            'shop_name', 'tagline', 'phone_number', 'email', 'address',
            'city', 'state', 'pincode', 'gstin', 'invoice_prefix',
            'currency_symbol', 'low_stock_threshold_default',
            'receipt_footer_note', 'terms_and_conditions'
        ]
        widgets = {
            'shop_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., ElectroPro Electronics'}),
            'tagline': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Authorized Electrical Wholesale & Retail'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., +91 9876543210'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'e.g., billing@electroshop.com'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Shop Address'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'gstin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 19AAAAA0000A1Z5'}),
            'invoice_prefix': forms.TextInput(attrs={'class': 'form-control'}),
            'currency_symbol': forms.TextInput(attrs={'class': 'form-control'}),
            'low_stock_threshold_default': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'receipt_footer_note': forms.TextInput(attrs={'class': 'form-control'}),
            'terms_and_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

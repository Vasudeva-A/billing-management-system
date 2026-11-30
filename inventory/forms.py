from django import forms
from decimal import Decimal
from .models import StockAdjustment
from products.models import Product


class StockAdjustmentForm(forms.ModelForm):
    class Meta:
        model = StockAdjustment
        fields = ['product', 'action', 'reason_code', 'quantity', 'explanation']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select select2-enable', 'id': 'adjustProductSelect'}),
            'action': forms.Select(attrs={'class': 'form-select', 'id': 'adjustActionSelect'}),
            'reason_code': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Enter quantity to adjust (e.g. 5.5)',
                'min': '0.01'
            }),
            'explanation': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Reason for adjustment (e.g., Wire damaged during storage, physical count found extra 10 metres)...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True).order_by('name')

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')
        action = cleaned_data.get('action')
        quantity = cleaned_data.get('quantity')

        if product and action and quantity:
            if quantity <= Decimal('0.00'):
                raise forms.ValidationError("Adjustment quantity must be greater than zero.")

            # Rule: Prevent negative stock by default
            if action == 'SUBTRACT' and product.available_quantity < quantity:
                raise forms.ValidationError(
                    f"Cannot subtract {quantity} {product.unit}! Available stock for '{product.name}' is only {product.available_quantity} {product.unit}."
                )

        return cleaned_data

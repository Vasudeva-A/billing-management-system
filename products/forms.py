from django import forms
from .models import Product
from categories.models import Category


class ProductForm(forms.ModelForm):
    sku = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'id': 'productSkuInput',
            'placeholder': 'Leave empty to auto-generate (or scan existing barcode)'
        }),
        help_text="Leave blank to auto-generate unique 12-digit barcode"
    )

    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'category', 'brand',
            'purchase_price', 'retail_price', 'wholesale_price',
            'available_quantity', 'unit', 'minimum_stock',
            'gst_percentage', 'is_cut_to_length', 'product_image',
            'description', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Polycab 2.5 sq mm Flame Retardant Copper Wire (Red)'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'brand': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Polycab, Havells, Philips, Anchor, Legrand'
            }),
            'purchase_price': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'
            }),
            'retail_price': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'
            }),
            'wholesale_price': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'
            }),
            'available_quantity': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'placeholder': '0.00'
            }),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'minimum_stock': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'placeholder': '5.00'
            }),
            'gst_percentage': forms.Select(attrs={'class': 'form-select'}),
            'is_cut_to_length': forms.CheckboxInput(attrs={
                'class': 'form-check-input', 'id': 'cutToLengthCheck'
            }),
            'product_image': forms.FileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3, 'placeholder': 'Technical specifications, rating (e.g. 230V 50Hz, 16A), warranty details...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input', 'id': 'productActiveCheck'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(is_active=True).order_by('name')
        if not self.instance.pk:
            self.fields['is_active'].initial = True

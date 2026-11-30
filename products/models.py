from django.db import models
from decimal import Decimal
from core.models import TimeStampedModel
from categories.models import Category


class Product(TimeStampedModel):
    """
    Electronics and Electrical Product Model.
    Supports standard items (Bulbs, Switches) and cut-to-length/decimal items (Wires, Cables, Pipes).
    """
    UNIT_CHOICES = [
        ('Piece', 'Piece (pc)'),
        ('Metre', 'Metre (m)'),
        ('Feet', 'Feet (ft)'),
        ('Kilogram', 'Kilogram (kg)'),
        ('Gram', 'Gram (g)'),
        ('Litre', 'Litre (L)'),
        ('Box', 'Box (box)'),
        ('Roll', 'Roll (roll)'),
        ('Set', 'Set (set)'),
    ]

    GST_CHOICES = [
        (Decimal('0.00'), '0% (Exempted)'),
        (Decimal('5.00'), '5% (Basic Electrical)'),
        (Decimal('12.00'), '12% (Electronics / Components)'),
        (Decimal('18.00'), '18% (Standard Electronics / Cables)'),
        (Decimal('28.00'), '28% (Luxury / AC / Heavy Equipment)'),
    ]

    product_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        verbose_name="Product ID"
    )
    name = models.CharField(max_length=200, verbose_name="Product Name", db_index=True)
    sku = models.CharField(max_length=60, unique=True, blank=True, null=True, verbose_name="SKU / Barcode", db_index=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name="Category"
    )
    brand = models.CharField(max_length=100, blank=True, verbose_name="Brand / Manufacturer")
    
    # Financial fields using Decimal to prevent precision errors
    purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Purchase Cost (₹)"
    )
    retail_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Retail Price (₹)"
    )
    wholesale_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Wholesale Price (₹)"
    )

    # Stock quantity supports decimals for measured products like 25.5 metres
    available_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Current Stock"
    )
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default='Piece',
        verbose_name="Measurement Unit"
    )
    minimum_stock = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('5.00'),
        verbose_name="Low Stock Alert Threshold"
    )
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        choices=GST_CHOICES,
        default=Decimal('18.00'),
        verbose_name="GST %"
    )

    product_image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True,
        verbose_name="Product Image"
    )
    description = models.TextField(blank=True, verbose_name="Product Description / Specifications")
    is_cut_to_length = models.BooleanField(
        default=False,
        verbose_name="Cut-to-Length / Measured Item",
        help_text="Check for wires, cables, pipes, and other fractional sales items."
    )
    is_active = models.BooleanField(default=True, verbose_name="Active for Sale")

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.product_id})"

    @classmethod
    def generate_unique_barcode(cls):
        """
        Generate a unique 12-digit standard retail barcode (starts with 890 prefix).
        Guaranteed to be unique across all products.
        """
        import random
        while True:
            candidate = f"890{random.randint(100000000, 999999999)}"
            if not cls.objects.filter(sku=candidate).exists():
                return candidate

    def save(self, *args, **kwargs):
        if not self.product_id:
            # Generate sequential Product ID PRD-1001, PRD-1002, etc.
            last_prod = Product.objects.all().order_by('id').last()
            next_num = 1001 if not last_prod else last_prod.id + 1001
            self.product_id = f"PRD-{next_num}"

        # Automatic Barcode / SKU generation if left blank
        if not self.sku or not str(self.sku).strip():
            self.sku = self.generate_unique_barcode()
        
        # Auto-detect cut-to-length units
        if self.unit in ['Metre', 'Feet', 'Kilogram', 'Litre']:
            self.is_cut_to_length = True

        super().save(*args, **kwargs)

    @property
    def is_low_stock(self):
        """Returns True if stock is positive but at or below minimum threshold."""
        return Decimal('0.00') < self.available_quantity <= self.minimum_stock

    @property
    def is_out_of_stock(self):
        """Returns True if quantity is zero or less."""
        return self.available_quantity <= Decimal('0.00')

    @property
    def stock_valuation(self):
        """Valuation of current stock at purchase cost."""
        return (self.available_quantity * self.purchase_price).quantize(Decimal('0.01'))

    @property
    def retail_valuation(self):
        """Potential revenue of stock at retail selling price."""
        return (self.available_quantity * self.retail_price).quantize(Decimal('0.01'))

    @property
    def margin_per_unit(self):
        """Gross margin per retail sale."""
        return (self.retail_price - self.purchase_price).quantize(Decimal('0.01'))

    @property
    def margin_percentage(self):
        """Gross margin percentage on retail price."""
        if self.retail_price > 0:
            return (((self.retail_price - self.purchase_price) / self.retail_price) * 100).quantize(Decimal('0.1'))
        return Decimal('0.0')

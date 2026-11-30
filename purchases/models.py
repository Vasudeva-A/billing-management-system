from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from core.models import TimeStampedModel
from suppliers.models import Supplier
from products.models import Product


class Purchase(TimeStampedModel):
    """
    Purchase Order / Inward Stock Entry from suppliers.
    """
    PAYMENT_STATUS_CHOICES = [
        ('PAID', 'Fully Paid'),
        ('PARTIALLY_PAID', 'Partially Paid'),
        ('UNPAID', 'Unpaid / Credit'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI / GPay / PhonePe'),
        ('BANK_TRANSFER', 'NEFT / RTGS / Bank Transfer'),
        ('CHEQUE', 'Cheque'),
        ('CREDIT', 'Supplier Credit (Later Payment)'),
    ]

    purchase_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
        verbose_name="Purchase No."
    )
    supplier_bill_no = models.CharField(
        max_length=60,
        blank=True,
        verbose_name="Supplier Bill / Invoice No."
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchases',
        verbose_name="Supplier"
    )
    purchase_date = models.DateField(default=timezone.now, verbose_name="Purchase Date")
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Subtotal (₹)"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Tax Amount (₹)"
    )
    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Discount (₹)"
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Total Inward Amount (₹)"
    )
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Paid Amount (₹)"
    )
    balance_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Balance Due (₹)"
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='PAID',
        verbose_name="Payment Status"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='CASH',
        verbose_name="Payment Method"
    )
    notes = models.TextField(blank=True, verbose_name="Remarks / Transport Details")
    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Created By"
    )

    class Meta:
        verbose_name = "Purchase"
        verbose_name_plural = "Purchases"
        ordering = ['-purchase_date', '-id']

    def __str__(self):
        return f"{self.purchase_number} - {self.supplier.name} (₹{self.total_amount})"

    def save(self, *args, **kwargs):
        if not self.purchase_number:
            today_str = timezone.now().strftime('%Y%m%d')
            count = Purchase.objects.filter(purchase_number__startswith=f"PUR-{today_str}").count() + 1
            self.purchase_number = f"PUR-{today_str}-{count:04d}"

        self.balance_amount = (self.total_amount - self.paid_amount).quantize(Decimal('0.01'))
        if self.balance_amount <= Decimal('0.00'):
            self.payment_status = 'PAID'
            self.balance_amount = Decimal('0.00')
        elif self.paid_amount > Decimal('0.00'):
            self.payment_status = 'PARTIALLY_PAID'
        else:
            self.payment_status = 'UNPAID'

        super().save(*args, **kwargs)


class PurchaseItem(TimeStampedModel):
    """
    Individual product line items in a purchase bill.
    """
    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name="Purchase Order"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='purchase_items',
        verbose_name="Product"
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Quantity"
    )
    unit_purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Purchase Rate (₹)"
    )
    tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Tax %"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Tax Amount (₹)"
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Total Cost (₹)"
    )

    class Meta:
        verbose_name = "Purchase Item"
        verbose_name_plural = "Purchase Items"

    def __str__(self):
        return f"{self.product.name} ({self.quantity} {self.product.unit}) - {self.purchase.purchase_number}"

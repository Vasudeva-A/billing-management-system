from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from core.models import TimeStampedModel
from customers.models import Customer
from products.models import Product


class Invoice(TimeStampedModel):
    """
    Sales Invoice Model.
    Supports Retail and Wholesale transactions, decimal quantities (wires/pipes/cables),
    GST computation, and credit tracking.
    """
    PAYMENT_STATUS_CHOICES = [
        ('PAID', 'Fully Paid'),
        ('PARTIALLY_PAID', 'Partially Paid'),
        ('UNPAID', 'Unpaid (Credit)'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI (GPay / PhonePe / Paytm)'),
        ('CARD', 'Debit / Credit Card'),
        ('NET_BANKING', 'Net Banking / IMPS'),
        ('CHEQUE', 'Cheque'),
        ('CREDIT', 'Store Credit / Pay Later'),
    ]

    DISCOUNT_TYPE_CHOICES = [
        ('FIXED', 'Fixed Amount (₹)'),
        ('PERCENTAGE', 'Percentage (%)'),
    ]

    invoice_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
        verbose_name="Invoice Number",
        db_index=True
    )
    invoice_date = models.DateTimeField(default=timezone.now, verbose_name="Invoice Date")
    
    # Customer Relationship (Optional for walk-in cash customers)
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='invoices',
        verbose_name="Registered Customer"
    )
    # Snapshots for walk-in or immutable customer data
    customer_name = models.CharField(max_length=150, default="Walk-in Customer", verbose_name="Customer Name")
    customer_mobile = models.CharField(max_length=20, blank=True, verbose_name="Mobile Number")
    customer_address = models.TextField(blank=True, verbose_name="Customer Address")
    customer_gstin = models.CharField(max_length=20, blank=True, verbose_name="Customer GSTIN")
    is_wholesale_bill = models.BooleanField(default=False, verbose_name="Wholesale Pricing Applied")

    # Financial breakdown
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Subtotal (₹)"
    )
    discount_type = models.CharField(
        max_length=15,
        choices=DISCOUNT_TYPE_CHOICES,
        default='FIXED',
        verbose_name="Discount Type"
    )
    discount_rate = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Discount Rate (₹ or %)"
    )
    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Total Discount (₹)"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="GST Tax Amount (₹)"
    )
    round_off = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Round Off (₹)"
    )
    final_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Grand Total (₹)"
    )
    paid_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Amount Received (₹)"
    )
    balance_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Pending Balance (₹)"
    )
    change_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Change Returned (₹)"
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
        verbose_name="Payment Mode"
    )
    payment_reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="UPI / Transaction Ref No."
    )
    notes = models.TextField(blank=True, verbose_name="Invoice Notes / Terms")
    is_cancelled = models.BooleanField(default=False, verbose_name="Cancelled Status")
    cancelled_reason = models.TextField(blank=True, verbose_name="Cancellation Reason")
    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Billed By"
    )

    class Meta:
        verbose_name = "Sales Invoice"
        verbose_name_plural = "Sales Invoices"
        ordering = ['-invoice_date', '-id']

    def __str__(self):
        return f"{self.invoice_number} | {self.customer_name} | ₹{self.final_amount}"

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            today_str = timezone.now().strftime('%Y%m%d')
            count = Invoice.objects.filter(invoice_number__startswith=f"INV-{today_str}").count() + 1
            self.invoice_number = f"INV-{today_str}-{count:04d}"

        # Calculate pending balance and payment status
        if self.final_amount > Decimal('0.00'):
            if self.paid_amount >= self.final_amount:
                self.payment_status = 'PAID'
                self.balance_amount = Decimal('0.00')
                self.change_amount = (self.paid_amount - self.final_amount).quantize(Decimal('0.01'))
            elif self.paid_amount > Decimal('0.00'):
                self.payment_status = 'PARTIALLY_PAID'
                self.balance_amount = (self.final_amount - self.paid_amount).quantize(Decimal('0.01'))
                self.change_amount = Decimal('0.00')
            else:
                self.payment_status = 'UNPAID'
                self.balance_amount = self.final_amount
                self.change_amount = Decimal('0.00')

        super().save(*args, **kwargs)

    @property
    def total_cost_price(self):
        """Sum of historical purchase cost of all sold items in this invoice."""
        from django.db.models import Sum, F
        val = self.items.aggregate(
            total=Sum(F('purchase_cost') * F('quantity'))
        )['total']
        return val or Decimal('0.00')

    @property
    def gross_profit(self):
        """Gross profit = (final_amount - tax_amount) - total_cost_price."""
        net_revenue = self.final_amount - self.tax_amount
        return (net_revenue - self.total_cost_price).quantize(Decimal('0.01'))


class InvoiceItem(TimeStampedModel):
    """
    Line items within an Invoice.
    Stores immutable price and cost snapshots for accurate historical reporting.
    Supports decimal quantities for cut-to-length items (wires, pipes, cables, ropes).
    """
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name="Invoice"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='invoice_items',
        verbose_name="Product"
    )
    # Snapshots to preserve exact details even if original product is edited later
    product_name = models.CharField(max_length=200, verbose_name="Product Name")
    product_sku = models.CharField(max_length=60, blank=True, verbose_name="SKU / Barcode")
    unit = models.CharField(max_length=20, default='Piece', verbose_name="Unit")
    
    # Measured quantity (e.g., 7.5 metres of wire, 5.5 feet of pipe, 3 pieces of bulb)
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Quantity"
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Rate per Unit (₹)"
    )
    purchase_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Historical Purchase Cost per Unit (₹)"
    )
    gst_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="GST %"
    )
    gst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="GST Amount (₹)"
    )
    discount_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Line Discount (₹)"
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Line Total (₹)"
    )

    class Meta:
        verbose_name = "Invoice Line Item"
        verbose_name_plural = "Invoice Line Items"

    def __str__(self):
        return f"{self.product_name} - {self.quantity} {self.unit} @ ₹{self.unit_price}"

    @property
    def line_subtotal(self):
        return (self.quantity * self.unit_price).quantize(Decimal('0.01'))

    @property
    def line_gross_profit(self):
        revenue_ex_tax = self.total_amount - self.gst_amount
        cost = self.purchase_cost * self.quantity
        return (revenue_ex_tax - cost).quantize(Decimal('0.01'))

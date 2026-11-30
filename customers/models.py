from django.db import models
from decimal import Decimal
from core.models import TimeStampedModel


class Customer(TimeStampedModel):
    """
    Customer profile for Retail and Wholesale clients.
    Supports credit limits, purchase summaries, and wholesale pricing.
    """
    CUSTOMER_TYPE_CHOICES = [
        ('RETAIL', 'Retail Customer'),
        ('WHOLESALE', 'Wholesale / B2B Client'),
    ]

    customer_type = models.CharField(
        max_length=20,
        choices=CUSTOMER_TYPE_CHOICES,
        default='RETAIL',
        verbose_name="Customer Type"
    )
    name = models.CharField(max_length=150, verbose_name="Customer / Contact Name", db_index=True)
    mobile = models.CharField(max_length=20, verbose_name="Mobile Number", db_index=True)
    email = models.EmailField(blank=True, verbose_name="Email Address")
    address = models.TextField(blank=True, verbose_name="Billing Address")

    # Wholesale / B2B Fields
    company_name = models.CharField(max_length=200, blank=True, verbose_name="Business / Enterprise Name")
    contact_person = models.CharField(max_length=100, blank=True, verbose_name="Contact Person")
    gstin = models.CharField(max_length=20, blank=True, verbose_name="GSTIN Number")
    credit_limit = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Credit Limit (₹)"
    )

    notes = models.TextField(blank=True, verbose_name="Internal Remarks")
    is_active = models.BooleanField(default=True, verbose_name="Active Status")

    class Meta:
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ['name']

    def __str__(self):
        if self.customer_type == 'WHOLESALE' and self.company_name:
            return f"{self.company_name} ({self.name} - {self.mobile})"
        return f"{self.name} ({self.mobile})"

    @property
    def display_name(self):
        if self.company_name:
            return f"{self.company_name} - {self.name}"
        return self.name

    @property
    def is_wholesale(self):
        return self.customer_type == 'WHOLESALE'

    @property
    def total_purchases_amount(self):
        """Total lifetime invoiced sales amount for this customer."""
        from django.db.models import Sum
        val = self.invoices.filter(is_cancelled=False).aggregate(total=Sum('final_amount'))['total']
        return val or Decimal('0.00')

    @property
    def total_paid_amount(self):
        """Total payments received from this customer."""
        from django.db.models import Sum
        val = self.invoices.filter(is_cancelled=False).aggregate(total=Sum('paid_amount'))['total']
        return val or Decimal('0.00')

    @property
    def pending_balance(self):
        """Outstanding credit balance owed by this customer."""
        from django.db.models import Sum
        val = self.invoices.filter(is_cancelled=False).aggregate(total=Sum('balance_amount'))['total']
        return val or Decimal('0.00')

    @property
    def invoice_count(self):
        return self.invoices.filter(is_cancelled=False).count()

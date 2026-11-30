from django.db import models
from decimal import Decimal
from core.models import TimeStampedModel


class Supplier(TimeStampedModel):
    """
    Suppliers / Vendors providing electronics and electrical components.
    Tracks purchase history and outstanding payable balance.
    """
    name = models.CharField(max_length=200, verbose_name="Supplier / Company Name", db_index=True)
    contact_person = models.CharField(max_length=120, blank=True, verbose_name="Contact Person")
    mobile = models.CharField(max_length=20, verbose_name="Mobile / Phone Number", db_index=True)
    email = models.EmailField(blank=True, verbose_name="Email Address")
    address = models.TextField(blank=True, verbose_name="Office / Warehouse Address")
    gstin = models.CharField(max_length=20, blank=True, verbose_name="GSTIN Number")
    bank_details = models.TextField(
        blank=True,
        verbose_name="Bank Account / UPI Details",
        help_text="Account No, IFSC, Bank Name or UPI ID for easy settlements"
    )
    is_active = models.BooleanField(default=True, verbose_name="Active Status")

    class Meta:
        verbose_name = "Supplier"
        verbose_name_plural = "Suppliers"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.contact_person or self.mobile})"

    @property
    def total_purchases_amount(self):
        from django.db.models import Sum
        val = self.purchases.aggregate(total=Sum('total_amount'))['total']
        return val or Decimal('0.00')

    @property
    def total_paid_amount(self):
        from django.db.models import Sum
        val = self.purchases.aggregate(total=Sum('paid_amount'))['total']
        return val or Decimal('0.00')

    @property
    def outstanding_balance(self):
        return (self.total_purchases_amount - self.total_paid_amount).quantize(Decimal('0.01'))

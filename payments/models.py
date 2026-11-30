from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from core.models import TimeStampedModel
from customers.models import Customer
from suppliers.models import Supplier
from billing.models import Invoice
from purchases.models import Purchase


class PaymentRecord(TimeStampedModel):
    """
    Financial Payment Transactions.
    Tracks money received from customers (settling credit invoices)
    or money paid out to suppliers.
    """
    TRANSACTION_TYPE_CHOICES = [
        ('CUSTOMER_INWARD', 'Customer Payment Received (+)'),
        ('SUPPLIER_OUTWARD', 'Supplier Payment Disbursed (-)'),
    ]

    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI (GPay / PhonePe / Paytm / BHIM)'),
        ('CARD', 'Credit / Debit Card'),
        ('BANK_TRANSFER', 'Bank Transfer (NEFT/RTGS/IMPS)'),
        ('CHEQUE', 'Cheque / DD'),
    ]

    receipt_number = models.CharField(
        max_length=40,
        unique=True,
        editable=False,
        verbose_name="Receipt / Voucher No."
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPE_CHOICES,
        default='CUSTOMER_INWARD',
        verbose_name="Payment Type"
    )
    
    # Associated Parties
    customer = models.ForeignKey(
        Customer,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name="Customer"
    )
    supplier = models.ForeignKey(
        Supplier,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name="Supplier"
    )

    # Associated Invoices or Purchases
    invoice = models.ForeignKey(
        Invoice,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='payment_records',
        verbose_name="Against Sales Invoice"
    )
    purchase = models.ForeignKey(
        Purchase,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='payment_records',
        verbose_name="Against Purchase Bill"
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Payment Amount (₹)"
    )
    payment_date = models.DateField(default=timezone.now, verbose_name="Payment Date")
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='CASH',
        verbose_name="Payment Mode"
    )
    transaction_reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Transaction Ref / Cheque No."
    )
    notes = models.TextField(blank=True, verbose_name="Remarks / Memo")
    recorded_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Recorded By"
    )

    class Meta:
        verbose_name = "Payment Record"
        verbose_name_plural = "Payment Records"
        ordering = ['-payment_date', '-id']

    def __str__(self):
        party = self.customer.name if self.customer else (self.supplier.name if self.supplier else 'General')
        return f"{self.receipt_number} - ₹{self.amount} ({party})"

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            prefix = "RCT" if self.transaction_type == 'CUSTOMER_INWARD' else "PAY"
            today_str = timezone.now().strftime('%Y%m%d')
            count = PaymentRecord.objects.filter(receipt_number__startswith=f"{prefix}-{today_str}").count() + 1
            self.receipt_number = f"{prefix}-{today_str}-{count:04d}"

        super().save(*args, **kwargs)

        # Automatically update related invoice if linked
        if self.invoice and self.transaction_type == 'CUSTOMER_INWARD':
            inv = self.invoice
            # Recalculate total payments for this invoice
            from django.db.models import Sum
            total_paid = inv.payment_records.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            inv.paid_amount = total_paid
            if inv.paid_amount >= inv.final_amount:
                inv.payment_status = 'PAID'
                inv.balance_amount = Decimal('0.00')
            elif inv.paid_amount > Decimal('0.00'):
                inv.payment_status = 'PARTIALLY_PAID'
                inv.balance_amount = inv.final_amount - inv.paid_amount
            else:
                inv.payment_status = 'UNPAID'
                inv.balance_amount = inv.final_amount
            inv.save()

        # Automatically update related purchase if linked
        if self.purchase and self.transaction_type == 'SUPPLIER_OUTWARD':
            pur = self.purchase
            from django.db.models import Sum
            total_paid = pur.payment_records.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
            pur.paid_amount = total_paid
            if pur.paid_amount >= pur.total_amount:
                pur.payment_status = 'PAID'
                pur.balance_amount = Decimal('0.00')
            elif pur.paid_amount > Decimal('0.00'):
                pur.payment_status = 'PARTIALLY_PAID'
                pur.balance_amount = pur.total_amount - pur.paid_amount
            else:
                pur.payment_status = 'UNPAID'
                pur.balance_amount = pur.total_amount
            pur.save()

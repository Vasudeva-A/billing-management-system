from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from core.models import TimeStampedModel
from products.models import Product


class StockTransaction(TimeStampedModel):
    """
    Complete audit trail of all inventory movements.
    Every sale, purchase, and manual adjustment creates a transaction record.
    """
    TRANSACTION_TYPES = [
        ('PURCHASE', 'Purchase Inflow (+)'),
        ('SALE', 'Sale Outflow (-)'),
        ('ADJUSTMENT_ADD', 'Manual Adjustment In (+)'),
        ('ADJUSTMENT_SUB', 'Manual Adjustment Out (-)'),
        ('DAMAGE', 'Damaged / Defective Stock (-)'),
        ('RETURN_IN', 'Customer Return Inflow (+)'),
        ('RETURN_OUT', 'Supplier Return Outflow (-)'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='stock_transactions',
        verbose_name="Product"
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES,
        verbose_name="Transaction Type"
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Quantity"
    )
    stock_before = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Stock Before"
    )
    stock_after = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Stock After"
    )
    reference_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Reference No. (Invoice / Purchase / Adjust)"
    )
    notes = models.TextField(blank=True, verbose_name="Reason / Notes")
    created_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Action Taken By"
    )

    class Meta:
        verbose_name = "Stock Transaction"
        verbose_name_plural = "Stock Transactions"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} | {self.get_transaction_type_display()} | {self.quantity} {self.product.unit}"


class StockAdjustment(TimeStampedModel):
    """
    Manual adjustments made by the shop owner (e.g. damaged bulbs, broken meters, stock taking).
    """
    ACTION_CHOICES = [
        ('ADD', 'Add Stock (+)'),
        ('SUBTRACT', 'Deduct Stock (-)'),
    ]

    REASON_CHOICES = [
        ('PHYSICAL_COUNT', 'Physical Count Discrepancy'),
        ('DAMAGED', 'Damaged / Defective Item'),
        ('EXPIRED_OR_OBSOLETE', 'Obsolete / Old Stock Write-off'),
        ('THEFT_OR_LOSS', 'Loss / Misplacement'),
        ('CORRECTION', 'Data Entry Correction'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='adjustments',
        verbose_name="Product"
    )
    action = models.CharField(max_length=10, choices=ACTION_CHOICES, default='SUBTRACT')
    reason_code = models.CharField(max_length=30, choices=REASON_CHOICES, default='PHYSICAL_COUNT')
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Quantity to Adjust"
    )
    explanation = models.TextField(verbose_name="Detailed Explanation")
    adjusted_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Adjusted By"
    )

    class Meta:
        verbose_name = "Stock Adjustment"
        verbose_name_plural = "Stock Adjustments"
        ordering = ['-created_at']

    def __str__(self):
        return f"Adjust {self.product.name}: {self.get_action_display()} {self.quantity}"

import json
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Purchase, PurchaseItem
from products.models import Product
from suppliers.models import Supplier
from inventory.models import StockTransaction
from payments.models import PaymentRecord


def parse_decimal(value, default='0.00'):
    try:
        if value is None or str(value).strip() == '':
            return Decimal(default)
        return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:
        return Decimal(default)


@transaction.atomic
def process_purchase_order(user, post_data):
    """
    Handles inward stock purchase from suppliers:
    - Atomically saves purchase and item lines
    - Increases product stock
    - Updates purchase price
    - Creates StockTransaction audit log
    - Records outward payment voucher if paid_amount > 0
    """
    items_json = post_data.get('items_json')
    if not items_json:
        raise ValidationError("Please add at least one product line to the purchase bill.")

    try:
        cart_items = json.loads(items_json)
    except Exception:
        raise ValidationError("Invalid purchase item payload.")

    if not cart_items or len(cart_items) == 0:
        raise ValidationError("Please add at least one product line.")

    supplier_id = post_data.get('supplier_id')
    if not supplier_id:
        raise ValidationError("Please select a supplier.")

    supplier = Supplier.objects.get(id=supplier_id)
    supplier_bill_no = post_data.get('supplier_bill_no', '').strip()
    purchase_date = post_data.get('purchase_date') or timezone.localdate()
    payment_method = post_data.get('payment_method', 'CASH')
    paid_amount_input = parse_decimal(post_data.get('paid_amount', '0.00'))
    notes = post_data.get('notes', '').strip()

    calculated_subtotal = Decimal('0.00')
    calculated_tax = Decimal('0.00')
    validated_items = []

    for item in cart_items:
        prod_id = item.get('product_id')
        qty = parse_decimal(item.get('quantity'), '0.00')
        rate = parse_decimal(item.get('unit_purchase_price'), '0.00')
        tax_pct = parse_decimal(item.get('tax_percentage', '0.00'))

        if qty <= Decimal('0.00'):
            raise ValidationError(f"Quantity must be greater than zero.")

        try:
            product = Product.objects.select_for_update().get(id=prod_id)
        except Product.DoesNotExist:
            raise ValidationError(f"Product ID '{prod_id}' not found.")

        line_subtotal = (qty * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        line_tax = ((line_subtotal * tax_pct) / Decimal('100.00')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        line_total = line_subtotal + line_tax

        calculated_subtotal += line_subtotal
        calculated_tax += line_tax

        validated_items.append({
            'product': product,
            'quantity': qty,
            'unit_purchase_price': rate,
            'tax_percentage': tax_pct,
            'tax_amount': line_tax,
            'total_amount': line_total,
        })

    total_amount = calculated_subtotal + calculated_tax
    paid_amount = min(paid_amount_input, total_amount) if payment_method == 'CREDIT' else (paid_amount_input or total_amount)

    purchase = Purchase(
        supplier=supplier,
        supplier_bill_no=supplier_bill_no,
        purchase_date=purchase_date,
        subtotal=calculated_subtotal,
        tax_amount=calculated_tax,
        total_amount=total_amount,
        paid_amount=paid_amount,
        payment_method=payment_method,
        notes=notes,
        created_by=user,
    )
    purchase.save()

    # Save purchase items and increase inventory stock
    for itm in validated_items:
        prod = itm['product']
        qty = itm['quantity']
        rate = itm['unit_purchase_price']

        PurchaseItem.objects.create(
            purchase=purchase,
            product=prod,
            quantity=qty,
            unit_purchase_price=rate,
            tax_percentage=itm['tax_percentage'],
            tax_amount=itm['tax_amount'],
            total_amount=itm['total_amount'],
        )

        # Update product stock & cost
        stock_before = prod.available_quantity
        stock_after = stock_before + qty
        prod.available_quantity = stock_after
        # Optionally update product purchase price to latest acquisition rate
        if rate > Decimal('0.00'):
            prod.purchase_price = rate
        prod.save()

        # Audit stock transaction
        StockTransaction.objects.create(
            product=prod,
            transaction_type='PURCHASE',
            quantity=qty,
            stock_before=stock_before,
            stock_after=stock_after,
            reference_number=purchase.purchase_number,
            notes=f"Inward Purchase from {supplier.name} (Bill #{supplier_bill_no or '-'})",
            created_by=user
        )

    # Record payout if paid
    if paid_amount > Decimal('0.00'):
        PaymentRecord.objects.create(
            transaction_type='SUPPLIER_OUTWARD',
            supplier=supplier,
            purchase=purchase,
            amount=paid_amount,
            payment_date=purchase_date,
            payment_method=payment_method if payment_method != 'CREDIT' else 'CASH',
            transaction_reference=supplier_bill_no or purchase.purchase_number,
            notes=f"Paid on purchase {purchase.purchase_number}",
            recorded_by=user
        )

    return purchase

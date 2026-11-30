import json
from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import Invoice, InvoiceItem
from products.models import Product
from customers.models import Customer
from inventory.models import StockTransaction
from payments.models import PaymentRecord


def parse_decimal(value, default='0.00'):
    """Safe helper to convert string or float to Decimal."""
    try:
        if value is None or str(value).strip() == '':
            return Decimal(default)
        return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except Exception:
        return Decimal(default)


@transaction.atomic
def process_pos_sale(user, post_data):
    """
    Core business service for processing POS sales.
    Enforces atomic transactions, Decimal financial integrity,
    and automatic inventory stock deduction with audit logging.
    """
    items_json = post_data.get('items_json')
    if not items_json:
        raise ValidationError("Your bill cart is empty. Please add at least one product.")

    try:
        cart_items = json.loads(items_json)
    except Exception:
        raise ValidationError("Invalid cart data format.")

    if not cart_items or len(cart_items) == 0:
        raise ValidationError("Your bill cart is empty. Please add at least one product.")

    # Customer handling
    customer_id = post_data.get('customer_id')
    customer = None
    customer_name = post_data.get('customer_name', 'Walk-in Customer').strip() or 'Walk-in Customer'
    customer_mobile = post_data.get('customer_mobile', '').strip()
    customer_address = post_data.get('customer_address', '').strip()
    customer_gstin = post_data.get('customer_gstin', '').strip()
    is_wholesale = post_data.get('is_wholesale_bill') == 'true' or post_data.get('is_wholesale_bill') == '1'

    if customer_id:
        try:
            customer = Customer.objects.get(id=customer_id)
            customer_name = customer.display_name
            customer_mobile = customer.mobile
            customer_address = customer.address
            customer_gstin = customer.gstin
            if customer.customer_type == 'WHOLESALE':
                is_wholesale = True
        except Customer.DoesNotExist:
            pass

    # Financial inputs
    discount_type = post_data.get('discount_type', 'FIXED')
    discount_rate = parse_decimal(post_data.get('discount_rate', '0.00'))
    payment_method = post_data.get('payment_method', 'CASH')
    payment_reference = post_data.get('payment_reference', '').strip()
    paid_amount_input = parse_decimal(post_data.get('paid_amount', '0.00'))
    notes = post_data.get('notes', '').strip()

    # Pre-validate all products and quantities
    calculated_subtotal = Decimal('0.00')
    calculated_tax = Decimal('0.00')
    validated_items = []

    for item in cart_items:
        prod_id = item.get('product_id')
        qty = parse_decimal(item.get('quantity'), '0.00')
        price = parse_decimal(item.get('unit_price'), '0.00')
        line_discount = parse_decimal(item.get('discount_amount', '0.00'))

        if qty <= Decimal('0.00'):
            raise ValidationError(f"Invalid quantity ({qty}) entered for product.")

        try:
            product = Product.objects.select_for_update().get(id=prod_id, is_active=True)
        except Product.DoesNotExist:
            raise ValidationError(f"Product ID '{prod_id}' not found or deactivated.")

        # Stock check: Prevent selling more than available stock
        if product.available_quantity < qty:
            raise ValidationError(
                f"Insufficient stock for '{product.name}'! "
                f"Requested: {qty} {product.unit}, Available: {product.available_quantity} {product.unit}."
            )

        line_subtotal = (qty * price).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) - line_discount
        if line_subtotal < Decimal('0.00'):
            line_subtotal = Decimal('0.00')

        gst_pct = product.gst_percentage or Decimal('0.00')
        # GST included or added: In electrical POS, rate * qty = taxable subtotal, and GST calculated on that
        line_gst = ((line_subtotal * gst_pct) / Decimal('100.00')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        line_total = (line_subtotal + line_gst).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

        calculated_subtotal += line_subtotal
        calculated_tax += line_gst

        validated_items.append({
            'product': product,
            'quantity': qty,
            'unit_price': price,
            'purchase_cost': product.purchase_price,
            'gst_percentage': gst_pct,
            'gst_amount': line_gst,
            'discount_amount': line_discount,
            'total_amount': line_total,
        })

    # Overall Discount computation
    total_discount = Decimal('0.00')
    if discount_type == 'PERCENTAGE':
        total_discount = ((calculated_subtotal * discount_rate) / Decimal('100.00')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    else:
        total_discount = discount_rate

    taxable_subtotal = calculated_subtotal - total_discount
    if taxable_subtotal < Decimal('0.00'):
        taxable_subtotal = Decimal('0.00')

    gross_total = (taxable_subtotal + calculated_tax).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    final_amount = gross_total
    round_off = Decimal('0.00')

    # Determine paid amount
    paid_amount = paid_amount_input
    if payment_method == 'CREDIT':
        # Default unpaid or partial
        paid_amount = min(paid_amount_input, final_amount)
    elif paid_amount == Decimal('0.00') and payment_method in ['CASH', 'UPI', 'CARD', 'NET_BANKING']:
        # If user left paid amount blank on full cash/UPI payment, default to exact full amount
        paid_amount = final_amount

    # Create Invoice record
    invoice = Invoice(
        customer=customer,
        customer_name=customer_name,
        customer_mobile=customer_mobile,
        customer_address=customer_address,
        customer_gstin=customer_gstin,
        is_wholesale_bill=is_wholesale,
        subtotal=calculated_subtotal,
        discount_type=discount_type,
        discount_rate=discount_rate,
        discount_amount=total_discount,
        tax_amount=calculated_tax,
        round_off=round_off,
        final_amount=final_amount,
        paid_amount=paid_amount,
        payment_method=payment_method,
        payment_reference=payment_reference,
        notes=notes,
        created_by=user,
    )
    invoice.save()

    # Save Line Items and Deduct Inventory Stock
    for item_data in validated_items:
        prod = item_data['product']
        qty = item_data['quantity']

        InvoiceItem.objects.create(
            invoice=invoice,
            product=prod,
            product_name=prod.name,
            product_sku=prod.sku or '',
            unit=prod.unit,
            quantity=qty,
            unit_price=item_data['unit_price'],
            purchase_cost=item_data['purchase_cost'],
            gst_percentage=item_data['gst_percentage'],
            gst_amount=item_data['gst_amount'],
            discount_amount=item_data['discount_amount'],
            total_amount=item_data['total_amount'],
        )

        # Inventory Reduction
        stock_before = prod.available_quantity
        stock_after = stock_before - qty
        prod.available_quantity = stock_after
        prod.save()

        # Audit Stock Transaction Log
        StockTransaction.objects.create(
            product=prod,
            transaction_type='SALE',
            quantity=qty,
            stock_before=stock_before,
            stock_after=stock_after,
            reference_number=invoice.invoice_number,
            notes=f"Sales Bill #{invoice.invoice_number} to {customer_name}",
            created_by=user
        )

    # If any payment was collected at invoice time, create linked payment record
    if paid_amount > Decimal('0.00'):
        PaymentRecord.objects.create(
            transaction_type='CUSTOMER_INWARD',
            customer=customer,
            invoice=invoice,
            amount=min(paid_amount, final_amount),
            payment_date=timezone.localdate(),
            payment_method=payment_method if payment_method != 'CREDIT' else 'CASH',
            transaction_reference=payment_reference or invoice.invoice_number,
            notes=f"Collected at bill generation for {invoice.invoice_number}",
            recorded_by=user
        )

    return invoice


@transaction.atomic
def cancel_invoice(invoice, user, reason="Cancelled by Administrator"):
    """
    Safely cancel a sales invoice and restore deducted stock to inventory.
    """
    if invoice.is_cancelled:
        raise ValidationError("This invoice has already been cancelled.")

    invoice.is_cancelled = True
    invoice.cancelled_reason = reason
    invoice.save()

    # Reverse stock deductions
    for item in invoice.items.all():
        prod = item.product
        stock_before = prod.available_quantity
        stock_after = stock_before + item.quantity
        prod.available_quantity = stock_after
        prod.save()

        StockTransaction.objects.create(
            product=prod,
            transaction_type='RETURN_IN',
            quantity=item.quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            reference_number=f"CANCEL-{invoice.invoice_number}",
            notes=f"Stock restored: Cancellation of {invoice.invoice_number}. Reason: {reason}",
            created_by=user
        )

    return invoice

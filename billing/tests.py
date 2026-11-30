from django.test import TestCase
from django.contrib.auth.models import User
from decimal import Decimal
import json

from categories.models import Category
from products.models import Product
from customers.models import Customer
from suppliers.models import Supplier
from billing.models import Invoice, InvoiceItem
from billing.services import process_pos_sale, cancel_invoice
from billing.pdf_generator import generate_invoice_pdf
from purchases.services import process_purchase_order
from payments.models import PaymentRecord
from django.core.exceptions import ValidationError


class DynamicBillingTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='shopkeeper', password='password123', is_staff=True)
        self.category = Category.objects.create(name='Wires & Conduit')
        
        # Cut-to-length wire product
        self.wire = Product.objects.create(
            name='Copper Wire 1.5mm',
            sku='TEST-WIRE',
            category=self.category,
            purchase_price=Decimal('30.00'),
            retail_price=Decimal('50.00'),
            wholesale_price=Decimal('40.00'),
            available_quantity=Decimal('100.00'),
            unit='Metre',
            is_cut_to_length=True,
            gst_percentage=Decimal('18.00'),
        )

        # Cut-to-length PVC pipe product
        self.pipe = Product.objects.create(
            name='PVC Pipe 20mm',
            sku='TEST-PIPE',
            category=self.category,
            purchase_price=Decimal('20.00'),
            retail_price=Decimal('30.00'),
            wholesale_price=Decimal('25.00'),
            available_quantity=Decimal('80.00'),
            unit='Feet',
            is_cut_to_length=True,
            gst_percentage=Decimal('18.00'),
        )

        # Discrete bulb product
        self.bulb = Product.objects.create(
            name='LED Bulb 9W',
            sku='TEST-BULB',
            category=self.category,
            purchase_price=Decimal('70.00'),
            retail_price=Decimal('120.00'),
            wholesale_price=Decimal('90.00'),
            available_quantity=Decimal('50.00'),
            unit='Piece',
            is_cut_to_length=False,
            gst_percentage=Decimal('12.00'),
        )

        # Supplier
        self.supplier = Supplier.objects.create(
            name='Havells India Depot',
            mobile='9831111111',
            contact_person='Sunil'
        )

        # Wholesale customer
        self.wholesale_customer = Customer.objects.create(
            customer_type='WHOLESALE',
            name='M/s Bengal Electric',
            mobile='9830000000',
            company_name='Bengal Electric Enterprise'
        )

    def test_cut_to_length_decimal_billing_wire(self):
        """
        Verify Example from requirement:
        Copper Wire: Price ₹50 per metre, purchase: 7.5 metres => Subtotal = ₹375.
        Plus 18% GST (₹67.50) => Total = ₹442.50.
        Stock reduces from 100.00 to 92.50.
        """
        cart_data = [{
            'product_id': self.wire.id,
            'quantity': '7.5',
            'unit_price': '50.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Ramesh Kumar',
            'customer_mobile': '9876543210',
            'payment_method': 'CASH',
            'paid_amount': '442.50'
        }

        invoice = process_pos_sale(self.user, post_data)
        self.assertEqual(invoice.items.count(), 1)

        item = invoice.items.first()
        self.assertEqual(item.quantity, Decimal('7.50'))
        self.assertEqual(item.unit, 'Metre')
        self.assertEqual(item.line_subtotal, Decimal('375.00'))
        self.assertEqual(item.gst_amount, Decimal('67.50'))
        self.assertEqual(item.total_amount, Decimal('442.50'))
        self.assertEqual(invoice.final_amount, Decimal('442.50'))

        # Check stock deduction
        self.wire.refresh_from_db()
        self.assertEqual(self.wire.available_quantity, Decimal('92.50'))

    def test_cut_to_length_decimal_billing_pipe(self):
        """
        Verify Example from requirement:
        PVC Pipe: Price ₹30 per feet, customer purchases: 5.5 feet => ₹165.
        Plus 18% GST (₹29.70) => Total = ₹194.70.
        """
        cart_data = [{
            'product_id': self.pipe.id,
            'quantity': '5.5',
            'unit_price': '30.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Walk-in',
            'payment_method': 'CASH',
            'paid_amount': '194.70'
        }

        invoice = process_pos_sale(self.user, post_data)
        item = invoice.items.first()
        self.assertEqual(item.quantity, Decimal('5.50'))
        self.assertEqual(item.unit, 'Feet')
        self.assertEqual(item.line_subtotal, Decimal('165.00'))
        self.assertEqual(item.gst_amount, Decimal('29.70'))
        self.assertEqual(item.total_amount, Decimal('194.70'))

        self.pipe.refresh_from_db()
        self.assertEqual(self.pipe.available_quantity, Decimal('74.50'))

    def test_discrete_piece_billing_bulb(self):
        """
        Verify Example from requirement:
        LED Bulb: Price: ₹120 per piece, customer purchases: 3 pieces => ₹360.
        Plus 12% GST (₹43.20) => Total = ₹403.20.
        """
        cart_data = [{
            'product_id': self.bulb.id,
            'quantity': '3.0',
            'unit_price': '120.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Walk-in',
            'payment_method': 'CASH',
            'paid_amount': '403.20'
        }

        invoice = process_pos_sale(self.user, post_data)
        item = invoice.items.first()
        self.assertEqual(item.quantity, Decimal('3.00'))
        self.assertEqual(item.unit, 'Piece')
        self.assertEqual(item.line_subtotal, Decimal('360.00'))
        self.assertEqual(item.gst_amount, Decimal('43.20'))
        self.assertEqual(item.total_amount, Decimal('403.20'))

        self.bulb.refresh_from_db()
        self.assertEqual(self.bulb.available_quantity, Decimal('47.00'))

    def test_prevent_insufficient_stock(self):
        """Rule: Prevent selling more stock than available (no negative stock)."""
        cart_data = [{
            'product_id': self.wire.id,
            'quantity': '150.0', # Only 100 available
            'unit_price': '50.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Walk-in',
            'payment_method': 'CASH'
        }

        with self.assertRaises(ValidationError):
            process_pos_sale(self.user, post_data)

        # Stock should remain untouched
        self.wire.refresh_from_db()
        self.assertEqual(self.wire.available_quantity, Decimal('100.00'))

    def test_wholesale_customer_pricing(self):
        """When wholesale client is selected, wholesale price applies."""
        cart_data = [{
            'product_id': self.wire.id,
            'quantity': '20.0',
            'unit_price': '40.00', # Wholesale rate
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_id': str(self.wholesale_customer.id),
            'is_wholesale_bill': 'true',
            'payment_method': 'CREDIT',
            'paid_amount': '0.00'
        }

        invoice = process_pos_sale(self.user, post_data)
        self.assertTrue(invoice.is_wholesale_bill)
        self.assertEqual(invoice.payment_status, 'UNPAID')
        self.assertEqual(invoice.balance_amount, invoice.final_amount)

        # Outstanding customer balance should reflect the unpaid bill
        self.assertEqual(self.wholesale_customer.pending_balance, invoice.final_amount)

    def test_invoice_cancellation_restores_stock(self):
        """Cancelling an invoice must restore stock back into inventory."""
        cart_data = [{
            'product_id': self.bulb.id,
            'quantity': '5.0',
            'unit_price': '120.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Walk-in',
            'payment_method': 'CASH',
            'paid_amount': '672.00'
        }

        invoice = process_pos_sale(self.user, post_data)
        self.bulb.refresh_from_db()
        self.assertEqual(self.bulb.available_quantity, Decimal('45.00'))

        # Now cancel
        cancel_invoice(invoice, self.user, reason='Customer returned item')
        self.bulb.refresh_from_db()
        self.assertEqual(self.bulb.available_quantity, Decimal('50.00'))
        self.assertTrue(invoice.is_cancelled)

    def test_purchase_inward_increases_stock(self):
        """Inward supplier purchase increases product stock and records purchase item."""
        cart_data = [{
            'product_id': self.wire.id,
            'quantity': '50.0',
            'unit_purchase_price': '31.00',
            'tax_percentage': '18.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'supplier_id': str(self.supplier.id),
            'supplier_bill_no': 'BILL-9901',
            'payment_method': 'CASH',
            'paid_amount': '1829.00'
        }

        purchase = process_purchase_order(self.user, post_data)
        self.assertEqual(purchase.items.count(), 1)
        self.wire.refresh_from_db()
        self.assertEqual(self.wire.available_quantity, Decimal('150.00'))
        self.assertEqual(self.wire.purchase_price, Decimal('31.00'))

    def test_pdf_generation(self):
        """Verify that ReportLab produces valid non-empty PDF bytes."""
        cart_data = [{
            'product_id': self.bulb.id,
            'quantity': '2.0',
            'unit_price': '120.00',
            'discount_amount': '0.00'
        }]

        post_data = {
            'items_json': json.dumps(cart_data),
            'customer_name': 'Anita Sen',
            'payment_method': 'UPI',
            'paid_amount': '268.80'
        }

        invoice = process_pos_sale(self.user, post_data)
        pdf_bytes = generate_invoice_pdf(invoice)
        self.assertTrue(len(pdf_bytes) > 1000)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

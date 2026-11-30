import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone

from core.models import ShopSetting
from categories.models import Category
from products.models import Product
from customers.models import Customer
from suppliers.models import Supplier
from inventory.models import StockTransaction
from purchases.models import Purchase, PurchaseItem
from billing.models import Invoice, InvoiceItem
from payments.models import PaymentRecord


class Command(BaseCommand):
    help = "Seeds initial database with administrator user, electronics products, categories, customers, and test sales."

    def handle(self, *args, **kwargs):
        self.stdout.write("Initializing ElectroPro database seeding...")

        # 1. Admin Superuser
        admin_user, created = User.objects.get_or_create(username='admin')
        if created or not admin_user.is_staff:
            admin_user.set_password('admin123')
            admin_user.first_name = 'Subhash'
            admin_user.last_name = 'Mondal'
            admin_user.email = 'admin@electropro.com'
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Admin account created: admin / admin123"))
        else:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write("Admin account updated: admin / admin123")

        # 2. Shop Profile
        shop = ShopSetting.get_settings()
        shop.shop_name = "ElectroPro Electronics & Electricals"
        shop.tagline = "Authorized Wholesale & Retail Electricals & Hardware"
        shop.phone_number = "+91 98301 23456"
        shop.email = "billing@electropro.com"
        shop.address = "Shop 14-16, Power House Commercial Complex, Main Road"
        shop.city = "Kolkata"
        shop.state = "West Bengal"
        shop.pincode = "700001"
        shop.gstin = "19AAAAA1234A1Z5"
        shop.currency_symbol = "₹"
        shop.save()

        # 3. Categories
        categories_data = [
            ("Wires & Cables", "bi-lightning-charge", "primary", "Copper, Aluminum, Armoured, FR PVC Insulated Wires"),
            ("Switches & Sockets", "bi-plug", "success", "Modular switches, sockets, cover plates, regulator switches"),
            ("LED & Lighting", "bi-lightbulb", "warning", "LED bulbs, battens, downlights, flood lights, panel lamps"),
            ("Pipes & Conduit", "bi-water", "info", "PVC conduit pipes, bends, junction boxes, casing-capping"),
            ("MCB & Switchgear", "bi-shield-check", "danger", "Miniature Circuit Breakers, isolators, changeovers, DB boxes"),
            ("Batteries & Inverters", "bi-battery-charging", "dark", "Sine wave inverters, tubular storage batteries, solar UPS"),
            ("Fans & Appliances", "bi-fan", "secondary", "Ceiling fans, exhaust fans, water heaters, irons"),
        ]

        cats_map = {}
        for name, icon, badge, desc in categories_data:
            cat, _ = Category.objects.get_or_create(
                name=name,
                defaults={'icon': icon, 'badge_color': badge, 'description': desc, 'is_active': True}
            )
            cats_map[name] = cat

        # 4. Products (including cut-to-length wires & pipes, pieces, sets)
        products_data = [
            {
                'name': 'Polycab 1.5 sq mm FR Copper Wire (Red)',
                'sku': 'POLY-1.5-RED',
                'category': cats_map['Wires & Cables'],
                'brand': 'Polycab',
                'purchase_price': Decimal('32.00'),
                'retail_price': Decimal('45.00'),
                'wholesale_price': Decimal('38.00'),
                'available_quantity': Decimal('350.00'),
                'unit': 'Metre',
                'minimum_stock': Decimal('50.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': True,
                'description': 'Flame Retardant multi-strand flexible copper wire for residential lighting circuits.',
            },
            {
                'name': 'Havells 2.5 sq mm Life Shield Wire (Blue)',
                'sku': 'HAV-2.5-BLU',
                'category': cats_map['Wires & Cables'],
                'brand': 'Havells',
                'purchase_price': Decimal('52.00'),
                'retail_price': Decimal('70.00'),
                'wholesale_price': Decimal('60.00'),
                'available_quantity': Decimal('220.50'),
                'unit': 'Metre',
                'minimum_stock': Decimal('40.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': True,
                'description': 'Heat resistant FR PVC insulated copper cable suitable for AC and power circuits.',
            },
            {
                'name': 'Finolex 20mm Heavy Gauge PVC Conduit Pipe',
                'sku': 'FINO-PVC-20MM',
                'category': cats_map['Pipes & Conduit'],
                'brand': 'Finolex',
                'purchase_price': Decimal('18.00'),
                'retail_price': Decimal('28.00'),
                'wholesale_price': Decimal('22.00'),
                'available_quantity': Decimal('480.00'),
                'unit': 'Feet',
                'minimum_stock': Decimal('60.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': True,
                'description': 'Rigid PVC electrical conduit pipe for concealed wall wiring.',
            },
            {
                'name': 'Philips 9W Crystal White LED Bulb (B22)',
                'sku': 'PHIL-LED-9W',
                'category': cats_map['LED & Lighting'],
                'brand': 'Philips',
                'purchase_price': Decimal('68.00'),
                'retail_price': Decimal('110.00'),
                'wholesale_price': Decimal('85.00'),
                'available_quantity': Decimal('95.00'),
                'unit': 'Piece',
                'minimum_stock': Decimal('15.00'),
                'gst_percentage': Decimal('12.00'),
                'is_cut_to_length': False,
                'description': 'Energy efficient 9W Cool Day Light (6500K) LED bulb with 25000 hours lifespan.',
            },
            {
                'name': 'Syska 12W LED Concealed Downlight (Warm White)',
                'sku': 'SYS-DOWN-12W',
                'category': cats_map['LED & Lighting'],
                'brand': 'Syska',
                'purchase_price': Decimal('140.00'),
                'retail_price': Decimal('220.00'),
                'wholesale_price': Decimal('175.00'),
                'available_quantity': Decimal('8.00'), # Low stock trigger
                'unit': 'Piece',
                'minimum_stock': Decimal('10.00'),
                'gst_percentage': Decimal('12.00'),
                'is_cut_to_length': False,
                'description': 'Ultra-slim round false ceiling recess panel light with surge protector.',
            },
            {
                'name': 'Anchor Roma 6A 1-Way Modular Switch (White)',
                'sku': 'ANCH-ROMA-6A',
                'category': cats_map['Switches & Sockets'],
                'brand': 'Anchor Panasonic',
                'purchase_price': Decimal('22.00'),
                'retail_price': Decimal('42.00'),
                'wholesale_price': Decimal('32.00'),
                'available_quantity': Decimal('180.00'),
                'unit': 'Piece',
                'minimum_stock': Decimal('20.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': False,
                'description': 'Smooth rocker modular switch tested for 1,00,000 switching operations.',
            },
            {
                'name': 'Anchor Roma 16A 3-Pin Power Socket with Shutter',
                'sku': 'ANCH-ROMA-16A',
                'category': cats_map['Switches & Sockets'],
                'brand': 'Anchor Panasonic',
                'purchase_price': Decimal('56.00'),
                'retail_price': Decimal('95.00'),
                'wholesale_price': Decimal('74.00'),
                'available_quantity': Decimal('65.00'),
                'unit': 'Piece',
                'minimum_stock': Decimal('12.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': False,
                'description': 'Heavy duty modular power socket with safety shutters for appliances.',
            },
            {
                'name': 'Schneider Electric 16A Single Pole C-Curve MCB',
                'sku': 'SCHN-MCB-16A',
                'category': cats_map['MCB & Switchgear'],
                'brand': 'Schneider',
                'purchase_price': Decimal('135.00'),
                'retail_price': Decimal('210.00'),
                'wholesale_price': Decimal('170.00'),
                'available_quantity': Decimal('3.00'), # Low stock trigger
                'unit': 'Piece',
                'minimum_stock': Decimal('10.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': False,
                'description': 'Air circuit breaker for short circuit and overload line protection.',
            },
            {
                'name': 'Luminous 900VA Pure Sine Wave Inverter (Zelio 1100)',
                'sku': 'LUM-UPS-900',
                'category': cats_map['Batteries & Inverters'],
                'brand': 'Luminous',
                'purchase_price': Decimal('4600.00'),
                'retail_price': Decimal('5950.00'),
                'wholesale_price': Decimal('5300.00'),
                'available_quantity': Decimal('5.00'),
                'unit': 'Piece',
                'minimum_stock': Decimal('2.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': False,
                'description': 'Intelligent smart inverter with LCD display showing backup time in hours.',
            },
            {
                'name': 'Steel Grip Electrical Insulation Tape (Black)',
                'sku': 'TAPE-STEEL-BLK',
                'category': cats_map['Wires & Cables'],
                'brand': 'Steelgrip',
                'purchase_price': Decimal('8.00'),
                'retail_price': Decimal('15.00'),
                'wholesale_price': Decimal('10.00'),
                'available_quantity': Decimal('0.00'), # Out of stock test
                'unit': 'Piece',
                'minimum_stock': Decimal('20.00'),
                'gst_percentage': Decimal('18.00'),
                'is_cut_to_length': False,
                'description': 'Self-extinguishing PVC electrical tape for insulation joints.',
            },
        ]

        prods_map = {}
        for pdata in products_data:
            sku = pdata['sku']
            prod, _ = Product.objects.get_or_create(sku=sku, defaults=pdata)
            prods_map[sku] = prod

        # 5. Suppliers
        suppliers_data = [
            ("Havells India Ltd (Regional Branch)", "Arunavo Ghosh", "+91 98305 67890", "kolkata.sales@havells.com", "19AAAAH1234H1Z1"),
            ("Polycab Wires & Cables Central Agency", "Bikash Sengupta", "+91 98311 22334", "orders@polycabagency.com", "19AAAAP5678P1Z3"),
            ("Anchor Electrical Distributors Pvt Ltd", "Rajiv Agarwal", "+91 98318 99887", "sales@anchordist.com", "19AAAAA9876A1Z9"),
        ]

        supp_map = {}
        for name, cp, mob, em, gstin in suppliers_data:
            supp, _ = Supplier.objects.get_or_create(
                name=name,
                defaults={'contact_person': cp, 'mobile': mob, 'email': em, 'gstin': gstin, 'is_active': True}
            )
            supp_map[name] = supp

        # 6. Customers (Retail & Wholesale)
        customers_data = [
            ('RETAIL', 'Debabrata Mukherjee', '', '', '+91 98301 99001', 'debu@gmail.com', '7/2 Lake Gardens, Kolkata'),
            ('RETAIL', 'Pooja Sen', '', '', '+91 98302 88112', 'pooja.sen@yahoo.com', '12 Salt Lake Sector 1, Kolkata'),
            ('WHOLESALE', 'Gautam Das', 'M/s Maa Tara Electricals & Hardware', 'Gautam Das', '+91 98311 77665', 'maatarahardware@gmail.com', '105 B.T. Road, Baranagar, Kolkata', '19AABCM1234M1Z2', Decimal('25000.00')),
            ('WHOLESALE', 'Sunil Verma', 'Apex Electrical Engineering Contractors', 'Sunil Verma', '+91 98304 33221', 'apex.projects@gmail.com', 'Plot 45, Sector V, Salt Lake, Kolkata', '19AACCA4567A1Z8', Decimal('50000.00')),
        ]

        cust_map = {}
        for cdata in customers_data:
            ctype, name, comp, cp, mob, em, addr = cdata[:7]
            gstin = cdata[7] if len(cdata) > 7 else ''
            credit = cdata[8] if len(cdata) > 8 else Decimal('0.00')
            cust, _ = Customer.objects.get_or_create(
                mobile=mob,
                defaults={
                    'customer_type': ctype,
                    'name': name,
                    'company_name': comp,
                    'contact_person': cp,
                    'email': em,
                    'address': addr,
                    'gstin': gstin,
                    'credit_limit': credit,
                    'is_active': True
                }
            )
            cust_map[name] = cust

        # 7. Sample Initial Sales Invoices with Dynamic Metre/Feet Measurements
        # Invoice 1: Retail customer buying 7.5 metres of wire and 3 bulbs
        if not Invoice.objects.filter(invoice_number__icontains='SAMPLE-1').exists():
            c1 = cust_map['Debabrata Mukherjee']
            w_prod = prods_map['POLY-1.5-RED'] # Wire
            b_prod = prods_map['PHIL-LED-9W'] # Bulb

            inv1 = Invoice.objects.create(
                invoice_number='INV-20261119-0001',
                customer=c1,
                customer_name=c1.name,
                customer_mobile=c1.mobile,
                customer_address=c1.address,
                subtotal=Decimal('667.50'),
                tax_amount=Decimal('100.35'),
                final_amount=Decimal('768.00'),
                paid_amount=Decimal('768.00'),
                round_off=Decimal('0.15'),
                payment_status='PAID',
                payment_method='UPI',
                payment_reference='UPI/4321908871',
                created_by=admin_user,
            )
            # Item 1: 7.5 metres @ ₹45 = ₹337.50 + 18% GST (₹60.75) = ₹398.25
            InvoiceItem.objects.create(
                invoice=inv1,
                product=w_prod,
                product_name=w_prod.name,
                product_sku=w_prod.sku,
                unit='Metre',
                quantity=Decimal('7.50'),
                unit_price=Decimal('45.00'),
                purchase_cost=w_prod.purchase_price,
                gst_percentage=Decimal('18.00'),
                gst_amount=Decimal('60.75'),
                total_amount=Decimal('398.25')
            )
            # Item 2: 3 bulbs @ ₹110 = ₹330.00 + 12% GST (₹39.60) = ₹369.60
            InvoiceItem.objects.create(
                invoice=inv1,
                product=b_prod,
                product_name=b_prod.name,
                product_sku=b_prod.sku,
                unit='Piece',
                quantity=Decimal('3.00'),
                unit_price=Decimal('110.00'),
                purchase_cost=b_prod.purchase_price,
                gst_percentage=Decimal('12.00'),
                gst_amount=Decimal('39.60'),
                total_amount=Decimal('369.60')
            )

        # Invoice 2: Wholesale client with credit (Pending Balance)
        if not Invoice.objects.filter(invoice_number__icontains='SAMPLE-2').exists():
            c2 = cust_map['Gautam Das']
            pipe = prods_map['FINO-PVC-20MM'] # 50 feet pipe @ ₹22 (wholesale) = ₹1100
            switch = prods_map['ANCH-ROMA-6A'] # 20 switches @ ₹32 (wholesale) = ₹640

            inv2 = Invoice.objects.create(
                invoice_number='INV-20261119-0002',
                customer=c2,
                customer_name=c2.display_name,
                customer_mobile=c2.mobile,
                customer_address=c2.address,
                customer_gstin=c2.gstin,
                is_wholesale_bill=True,
                subtotal=Decimal('1740.00'),
                tax_amount=Decimal('313.20'),
                final_amount=Decimal('2053.00'),
                paid_amount=Decimal('500.00'), # Partial payment test
                balance_amount=Decimal('1553.00'),
                round_off=Decimal('-0.20'),
                payment_status='PARTIALLY_PAID',
                payment_method='CREDIT',
                created_by=admin_user,
            )
            # Item 1: 50.0 feet pipe
            InvoiceItem.objects.create(
                invoice=inv2,
                product=pipe,
                product_name=pipe.name,
                product_sku=pipe.sku,
                unit='Feet',
                quantity=Decimal('50.00'),
                unit_price=Decimal('22.00'),
                purchase_cost=pipe.purchase_price,
                gst_percentage=Decimal('18.00'),
                gst_amount=Decimal('198.00'),
                total_amount=Decimal('1298.00')
            )
            # Item 2: 20 switches
            InvoiceItem.objects.create(
                invoice=inv2,
                product=switch,
                product_name=switch.name,
                product_sku=switch.sku,
                unit='Piece',
                quantity=Decimal('20.00'),
                unit_price=Decimal('32.00'),
                purchase_cost=switch.purchase_price,
                gst_percentage=Decimal('18.00'),
                gst_amount=Decimal('115.20'),
                total_amount=Decimal('755.20')
            )

        self.stdout.write(self.style.SUCCESS("ElectroPro sample catalog, customers, and test sales successfully populated!"))

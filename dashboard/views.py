from django.views.generic import TemplateView
from django.utils import timezone
from django.db.models import Sum, Count, F, Q
from decimal import Decimal
import datetime
import json

from core.mixins import AdminRequiredMixin, PageContextMixin
from products.models import Product
from customers.models import Customer
from billing.models import Invoice, InvoiceItem
from purchases.models import Purchase
from payments.models import PaymentRecord


class DashboardIndexView(AdminRequiredMixin, PageContextMixin, TemplateView):
    """
    Central Intelligence Dashboard for Electronics & Electrical Store Owners.
    Aggregates financial KPIs, stock alerts, live time, charts, and recent activity.
    """
    template_name = 'dashboard/index.html'
    page_title = "Business Overview & KPIs"
    active_menu = "dashboard"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        current_year = today.year
        current_month = today.month

        # 1. Financial & Sales KPIs
        all_invoices = Invoice.objects.filter(is_cancelled=False)
        today_invoices = all_invoices.filter(invoice_date__date=today)

        today_sales = today_invoices.aggregate(total=Sum('final_amount'))['total'] or Decimal('0.00')
        today_invoice_count = today_invoices.count()

        total_sales = all_invoices.aggregate(total=Sum('final_amount'))['total'] or Decimal('0.00')
        total_invoices_count = all_invoices.count()

        # Estimated Gross Profit = Sum of gross profit across all valid invoice items
        all_invoice_items = InvoiceItem.objects.filter(invoice__is_cancelled=False)
        
        # Revenue ex tax
        # gross profit = (total_amount - gst_amount) - (purchase_cost * quantity)
        gross_profit_val = Decimal('0.00')
        for item in all_invoice_items:
            gross_profit_val += item.line_gross_profit

        # 2. Product & Inventory KPIs
        active_products = Product.objects.filter(is_active=True)
        total_products_count = active_products.count()

        low_stock_products = active_products.filter(
            available_quantity__lte=F('minimum_stock'),
            available_quantity__gt=0
        )
        low_stock_count = low_stock_products.count()

        out_of_stock_products = active_products.filter(available_quantity__lte=0)
        out_of_stock_count = out_of_stock_products.count()

        # Total Inventory Valuation
        total_stock_value = sum(p.stock_valuation for p in active_products if p.available_quantity > 0)

        # 3. Customer & Credit Balances
        total_customers_count = Customer.objects.filter(is_active=True).count()
        pending_invoices = all_invoices.filter(payment_status__in=['UNPAID', 'PARTIALLY_PAID'])
        pending_payment_amount = pending_invoices.aggregate(total=Sum('balance_amount'))['total'] or Decimal('0.00')
        pending_invoices_count = pending_invoices.count()

        # 4. Recent Activities
        recent_invoices = all_invoices.select_related('customer')[:7]
        recent_purchases = Purchase.objects.select_related('supplier').order_by('-purchase_date', '-id')[:5]

        # 5. Best-Selling Products (by quantity and revenue)
        best_sellers = (
            InvoiceItem.objects.filter(invoice__is_cancelled=False)
            .values('product__name', 'product__product_id', 'product__unit')
            .annotate(
                total_qty_sold=Sum('quantity'),
                total_revenue=Sum('total_amount')
            )
            .order_by('-total_qty_sold')[:5]
        )

        # 6. Chart.js Data Preparation: Last 7 Days Sales Trend
        daily_labels = []
        daily_sales = []
        for i in range(6, -1, -1):
            day_date = today - datetime.timedelta(days=i)
            day_total = all_invoices.filter(invoice_date__date=day_date).aggregate(
                s=Sum('final_amount')
            )['s'] or Decimal('0.00')
            
            daily_labels.append(day_date.strftime('%a (%d %b)'))
            daily_sales.append(float(day_total))

        # Monthly Sales Trend for Current Year (Jan to Dec)
        monthly_labels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        monthly_sales = []
        for m in range(1, 13):
            m_total = all_invoices.filter(
                invoice_date__year=current_year,
                invoice_date__month=m
            ).aggregate(s=Sum('final_amount'))['s'] or Decimal('0.00')
            monthly_sales.append(float(m_total))

        # Context packaging
        context.update({
            'today_sales': today_sales,
            'today_invoice_count': today_invoice_count,
            'total_sales': total_sales,
            'total_invoices_count': total_invoices_count,
            'gross_profit': gross_profit_val,
            'total_products_count': total_products_count,
            'low_stock_count': low_stock_count,
            'out_of_stock_count': out_of_stock_count,
            'low_stock_items': low_stock_products[:6],
            'out_of_stock_items': out_of_stock_products[:6],
            'total_stock_value': total_stock_value,
            'total_customers_count': total_customers_count,
            'pending_payment_amount': pending_payment_amount,
            'pending_invoices_count': pending_invoices_count,
            'pending_invoices_list': pending_invoices.select_related('customer')[:6],
            'recent_invoices': recent_invoices,
            'recent_purchases': recent_purchases,
            'best_sellers': best_sellers,
            'daily_labels_json': json.dumps(daily_labels),
            'daily_sales_json': json.dumps(daily_sales),
            'monthly_labels_json': json.dumps(monthly_labels),
            'monthly_sales_json': json.dumps(monthly_sales),
            'today_date': today,
        })
        return context

import csv
import io
import datetime
from decimal import Decimal
from django.views.generic import TemplateView, View
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count, F, Q

from core.mixins import AdminRequiredMixin, PageContextMixin
from core.models import ShopSetting
from billing.models import Invoice, InvoiceItem
from products.models import Product
from customers.models import Customer


def get_date_range(preset, start_str, end_str):
    today = timezone.localdate()
    if preset == 'today':
        return today, today
    elif preset == 'yesterday':
        yest = today - datetime.timedelta(days=1)
        return yest, yest
    elif preset == 'this_week':
        start = today - datetime.timedelta(days=today.weekday())
        return start, today
    elif preset == 'this_month':
        start = today.replace(day=1)
        return start, today
    elif preset == 'this_year':
        start = today.replace(month=1, day=1)
        return start, today
    elif start_str and end_str:
        try:
            s = datetime.datetime.strptime(start_str, '%Y-%m-%d').date()
            e = datetime.datetime.strptime(end_str, '%Y-%m-%d').date()
            return s, e
        except Exception:
            pass
    # Default to current month
    return today.replace(day=1), today


class SalesReportView(AdminRequiredMixin, PageContextMixin, TemplateView):
    """
    Comprehensive Sales & Business Profit Analytics Report.
    Calculates exact historical gross profit from invoice items.
    Supports CSV and PDF exports.
    """
    template_name = 'reports/sales_report.html'
    page_title = "Sales & Profit Business Reports"
    active_menu = "reports"

    def get(self, request, *args, **kwargs):
        preset = request.GET.get('preset', 'this_month')
        start_str = request.GET.get('start_date', '')
        end_str = request.GET.get('end_date', '')
        export_mode = request.GET.get('export', '')

        start_date, end_date = get_date_range(preset, start_str, end_str)

        invoices = Invoice.objects.filter(
            is_cancelled=False,
            invoice_date__date__gte=start_date,
            invoice_date__date__lte=end_date
        )

        invoice_items = InvoiceItem.objects.filter(
            invoice__is_cancelled=False,
            invoice__invoice_date__date__gte=start_date,
            invoice__invoice_date__date__lte=end_date
        ).select_related('product', 'invoice')

        total_revenue = invoices.aggregate(s=Sum('final_amount'))['s'] or Decimal('0.00')
        total_subtotal = invoices.aggregate(s=Sum('subtotal'))['s'] or Decimal('0.00')
        total_tax = invoices.aggregate(s=Sum('tax_amount'))['s'] or Decimal('0.00')
        total_discount = invoices.aggregate(s=Sum('discount_amount'))['s'] or Decimal('0.00')
        invoices_count = invoices.count()

        # Gross profit & total item costs
        total_purchase_cost = Decimal('0.00')
        total_gross_profit = Decimal('0.00')
        total_quantity_sold = Decimal('0.00')

        # Product-wise aggregation
        product_performance = {}
        for item in invoice_items:
            p_id = item.product.id
            if p_id not in product_performance:
                product_performance[p_id] = {
                    'product_id': item.product.product_id,
                    'name': item.product_name,
                    'unit': item.unit,
                    'quantity': Decimal('0.00'),
                    'revenue': Decimal('0.00'),
                    'cost': Decimal('0.00'),
                    'profit': Decimal('0.00'),
                }
            
            item_cost = item.purchase_cost * item.quantity
            item_profit = item.line_gross_profit
            
            product_performance[p_id]['quantity'] += item.quantity
            product_performance[p_id]['revenue'] += item.total_amount
            product_performance[p_id]['cost'] += item_cost
            product_performance[p_id]['profit'] += item_profit

            total_purchase_cost += item_cost
            total_gross_profit += item_profit
            total_quantity_sold += item.quantity

        prod_list = list(product_performance.values())
        prod_list.sort(key=lambda x: x['revenue'], reverse=True)

        best_selling = prod_list[:8]
        slow_moving = sorted(prod_list, key=lambda x: x['quantity'])[:8] if len(prod_list) > 0 else []

        # Zero sales products
        sold_prod_ids = set(product_performance.keys())
        zero_sales_products = Product.objects.filter(is_active=True).exclude(id__in=sold_prod_ids)[:10]

        # CSV Export
        if export_mode == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="Sales_Report_{start_date}_to_{end_date}.csv"'
            writer = csv.writer(response)
            writer.writerow(['Product ID', 'Product Name', 'Measurement Unit', 'Quantity Sold', 'Revenue (INR)', 'Purchase Cost (INR)', 'Gross Profit (INR)'])
            for p in prod_list:
                writer.writerow([p['product_id'], p['name'], p['unit'], p['quantity'], p['revenue'], p['cost'], p['profit']])
            writer.writerow([])
            writer.writerow(['TOTALS', '', '', total_quantity_sold, total_revenue, total_purchase_cost, total_gross_profit])
            return response

        context = self.get_context_data(
            preset=preset,
            start_date=start_date,
            end_date=end_date,
            invoices_count=invoices_count,
            total_revenue=total_revenue,
            total_subtotal=total_subtotal,
            total_tax=total_tax,
            total_discount=total_discount,
            total_purchase_cost=total_purchase_cost,
            total_gross_profit=total_gross_profit,
            total_quantity_sold=total_quantity_sold,
            product_performance=prod_list,
            best_selling=best_selling,
            slow_moving=slow_moving,
            zero_sales_products=zero_sales_products,
        )
        return self.render_to_response(context)


class StockValuationReportView(AdminRequiredMixin, PageContextMixin, TemplateView):
    template_name = 'reports/stock_report.html'
    page_title = "Inventory Valuation Report"
    active_menu = "reports"

    def get(self, request, *args, **kwargs):
        export_mode = request.GET.get('export', '')
        products = Product.objects.select_related('category').filter(is_active=True).order_by('name')

        total_cost_val = sum(p.stock_valuation for p in products if p.available_quantity > 0)
        total_retail_val = sum(p.retail_valuation for p in products if p.available_quantity > 0)

        if export_mode == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="Stock_Valuation_Report.csv"'
            writer = csv.writer(response)
            writer.writerow(['Product ID', 'Name', 'Category', 'Unit', 'Available Stock', 'Purchase Cost (INR)', 'Retail Price (INR)', 'Cost Valuation (INR)', 'Retail Valuation (INR)'])
            for p in products:
                writer.writerow([p.product_id, p.name, p.category.name, p.unit, p.available_quantity, p.purchase_price, p.retail_price, p.stock_valuation, p.retail_valuation])
            writer.writerow([])
            writer.writerow(['TOTALS', '', '', '', '', '', '', total_cost_val, total_retail_val])
            return response

        context = self.get_context_data(
            products=products,
            total_cost_valuation=total_cost_val,
            total_retail_valuation=total_retail_val,
        )
        return self.render_to_response(context)


class CustomerCreditReportView(AdminRequiredMixin, PageContextMixin, TemplateView):
    template_name = 'reports/customer_credit_report.html'
    page_title = "Customer Credit & Outstanding Balance Report"
    active_menu = "reports"

    def get(self, request, *args, **kwargs):
        export_mode = request.GET.get('export', '')
        customers = Customer.objects.filter(is_active=True).order_by('name')

        records = []
        for c in customers:
            pending = c.pending_balance
            if pending > 0:
                records.append({
                    'customer': c,
                    'total_billed': c.total_purchases_amount,
                    'total_paid': c.total_paid_amount,
                    'pending_balance': pending,
                    'credit_limit': c.credit_limit,
                })
        records.sort(key=lambda x: x['pending_balance'], reverse=True)

        total_credit_due = sum(r['pending_balance'] for r in records)

        if export_mode == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="Customer_Credit_Balance_Report.csv"'
            writer = csv.writer(response)
            writer.writerow(['Customer Name', 'Type', 'Mobile', 'GSTIN', 'Total Billed (INR)', 'Total Paid (INR)', 'Outstanding Due (INR)', 'Credit Limit (INR)'])
            for r in records:
                c = r['customer']
                writer.writerow([c.display_name, c.get_customer_type_display(), c.mobile, c.gstin, r['total_billed'], r['total_paid'], r['pending_balance'], r['credit_limit']])
            writer.writerow([])
            writer.writerow(['TOTAL DUE', '', '', '', '', '', total_credit_due, ''])
            return response

        context = self.get_context_data(
            records=records,
            total_credit_due=total_credit_due,
        )
        return self.render_to_response(context)

from django.db.models import F
from .models import ShopSetting


def shop_context(request):
    """
    Context processor to make shop configuration and quick business alerts
    available globally across all templates.
    """
    context = {
        'shop': ShopSetting.get_settings(),
        'quick_low_stock_count': 0,
        'quick_out_stock_count': 0,
        'quick_pending_payment_count': 0,
    }

    if request.user.is_authenticated:
        try:
            from products.models import Product
            from billing.models import Invoice

            context['quick_low_stock_count'] = Product.objects.filter(
                is_active=True,
                available_quantity__lte=F('minimum_stock'),
                available_quantity__gt=0
            ).count()
            
            context['quick_out_stock_count'] = Product.objects.filter(
                is_active=True,
                available_quantity__lte=0
            ).count()

            context['quick_pending_payment_count'] = Invoice.objects.filter(
                payment_status__in=['UNPAID', 'PARTIALLY_PAID']
            ).count()
        except Exception:
            # Models might not be migrated yet on initial setup
            pass

    return context

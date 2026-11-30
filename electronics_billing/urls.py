"""
electronics_billing URL Configuration
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Custom admin login handled by accounts app
    path('auth/', include('accounts.urls', namespace='accounts')),
    path('', include('dashboard.urls', namespace='dashboard')),
    path('products/', include('products.urls', namespace='products')),
    path('categories/', include('categories.urls', namespace='categories')),
    path('customers/', include('customers.urls', namespace='customers')),
    path('suppliers/', include('suppliers.urls', namespace='suppliers')),
    path('inventory/', include('inventory.urls', namespace='inventory')),
    path('purchases/', include('purchases.urls', namespace='purchases')),
    path('billing/', include('billing.urls', namespace='billing')),
    path('payments/', include('payments.urls', namespace='payments')),
    path('reports/', include('reports.urls', namespace='reports')),
    path('settings/', include('core.urls', namespace='core')),
    # Optional django built-in admin access
    path('django-admin/', admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

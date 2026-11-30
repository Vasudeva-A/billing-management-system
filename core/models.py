from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model that provides self-updating created_at and updated_at fields."""
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    class Meta:
        abstract = True


class ShopSetting(TimeStampedModel):
    """
    Shop profile and global configuration.
    Configurable by the shop owner without touching code.
    """
    shop_name = models.CharField(max_length=150, default="ElectroPro Electronics & Electricals")
    tagline = models.CharField(max_length=255, default="Wholesale & Retail Electrical Supplies", blank=True)
    phone_number = models.CharField(max_length=20, default="+91 98765 43210")
    email = models.EmailField(default="sales@electropro.com", blank=True)
    address = models.TextField(default="Shop No. 12, Main Market, Power Plaza, Electronics Street")
    city = models.CharField(max_length=100, default="Kolkata")
    state = models.CharField(max_length=100, default="West Bengal")
    pincode = models.CharField(max_length=10, default="700001")
    gstin = models.CharField(max_length=20, default="19AAAAA0000A1Z5", verbose_name="GSTIN Number", blank=True)
    invoice_prefix = models.CharField(max_length=10, default="INV")
    currency_symbol = models.CharField(max_length=5, default="₹")
    low_stock_threshold_default = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    receipt_footer_note = models.CharField(
        max_length=255, 
        default="Thank you for your business! Goods once sold can be exchanged within 7 days with invoice."
    )
    terms_and_conditions = models.TextField(
        default="1. Warranty as per manufacturer terms.\n2. Cut-to-length wires/cables are not returnable.\n3. Keep bill copy safe."
    )

    class Meta:
        verbose_name = "Shop Setting"
        verbose_name_plural = "Shop Settings"

    def __str__(self):
        return self.shop_name

    @classmethod
    def get_settings(cls):
        """Fetch singleton shop setting or create default."""
        setting, _ = cls.objects.get_or_create(id=1)
        return setting

from django.db import models
from django.utils.text import slugify
from core.models import TimeStampedModel


class Category(TimeStampedModel):
    """
    Product categories for organizing electronics and electrical stock.
    Examples: Wires & Cables, Switches & Sockets, LED & Lighting, PVC Pipes & Fittings, Circuit Protection & MCB
    """
    ICON_CHOICES = [
        ('bi-lightning-charge', '⚡ Lightning / Power'),
        ('bi-plug', '🔌 Plug / Socket'),
        ('bi-lightbulb', '💡 Lighting / Bulb'),
        ('bi-cpu', '🎛️ Electronics / Board'),
        ('bi-tools', '🔧 Tools & Hardware'),
        ('bi-shield-check', '🛡️ Safety / MCB / Fuse'),
        ('bi-battery-charging', '🔋 Battery & Inverter'),
        ('bi-fan', '🌀 Fan & Ventilation'),
        ('bi-water', '💧 Pipes & Plumbing'),
        ('bi-box-seam', '📦 General Electrical'),
    ]

    name = models.CharField(max_length=100, unique=True, verbose_name="Category Name")
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name="Description")
    icon = models.CharField(max_length=50, choices=ICON_CHOICES, default='bi-lightning-charge')
    badge_color = models.CharField(
        max_length=20,
        default='primary',
        choices=[
            ('primary', 'Blue'),
            ('success', 'Green'),
            ('warning', 'Yellow'),
            ('danger', 'Red'),
            ('info', 'Cyan'),
            ('secondary', 'Gray'),
            ('dark', 'Dark'),
        ]
    )
    is_active = models.BooleanField(default=True, verbose_name="Active Status")

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def product_count(self):
        return self.products.filter(is_active=True).count()

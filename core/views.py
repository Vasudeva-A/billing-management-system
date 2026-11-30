from django.views.generic import UpdateView
from django.contrib import messages
from django.urls import reverse_lazy
from .models import ShopSetting
from .forms import ShopSettingForm
from .mixins import AdminRequiredMixin, PageContextMixin


class ShopSettingUpdateView(AdminRequiredMixin, PageContextMixin, UpdateView):
    model = ShopSetting
    form_class = ShopSettingForm
    template_name = 'core/shop_settings.html'
    success_url = reverse_lazy('core:settings')
    page_title = "Shop Profile & Settings"
    active_menu = "settings"

    def get_object(self, queryset=None):
        return ShopSetting.get_settings()

    def form_valid(self, form):
        messages.success(self.request, "Shop settings updated successfully!")
        return super().form_valid(form)

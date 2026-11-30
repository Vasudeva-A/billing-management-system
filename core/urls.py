from django.urls import path
from .views import ShopSettingUpdateView

app_name = 'core'

urlpatterns = [
    path('', ShopSettingUpdateView.as_view(), name='settings'),
]

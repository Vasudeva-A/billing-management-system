from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse_lazy


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin ensuring user is authenticated and is an active staff/admin member.
    Provides helpful flash messages on forbidden access.
    """
    login_url = reverse_lazy('accounts:login')

    def test_func(self):
        return self.request.user.is_authenticated and (self.request.user.is_staff or self.request.user.is_superuser)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            messages.warning(self.request, "Please log in to access this business area.")
            return redirect(self.login_url)
        messages.error(self.request, "Access restricted to authorized shop administrators.")
        return redirect('dashboard:index')


class PageContextMixin:
    """
    Mixin to cleanly inject page titles, active sidebar menu items, and breadcrumbs.
    """
    page_title = "Electronics Shop Management"
    page_heading = None
    active_menu = "dashboard"
    breadcrumbs = []

    def get_page_title(self):
        return self.page_title

    def get_page_heading(self):
        return self.page_heading or self.get_page_title()

    def get_active_menu(self):
        return self.active_menu

    def get_breadcrumbs(self):
        return self.breadcrumbs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = self.get_page_title()
        context['page_heading'] = self.get_page_heading()
        context['active_menu'] = self.get_active_menu()
        context['breadcrumbs'] = self.get_breadcrumbs()
        return context

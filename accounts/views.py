from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth import login, logout
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.contrib import messages
from django.views import View
from .forms import AdminLoginForm


class AdminLoginView(LoginView):
    """
    Dedicated Glassmorphism Admin Login Page.
    Only allows staff / superuser access.
    """
    form_class = AdminLoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('dashboard:index')

    def form_valid(self, form):
        user = form.get_user()
        if not (user.is_staff or user.is_superuser):
            messages.error(
                self.request,
                "Access restricted: Only shop administrators and staff can log in."
            )
            return self.form_invalid(form)

        # Handle Remember Me
        remember_me = form.cleaned_data.get('remember_me')
        if not remember_me:
            # Session expires when user closes browser
            self.request.session.set_expiry(0)
        else:
            # Session lasts for 14 days (1209600 seconds)
            self.request.session.set_expiry(1209600)

        login(self.request, user)
        messages.success(self.request, f"Welcome back, {user.get_full_name() or user.username}! Have a productive day.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Invalid username or password. Please verify your credentials and try again.")
        return super().form_invalid(form)


class AdminLogoutView(View):
    """
    Handles logging out the administrator safely.
    """
    def post(self, request, *args, **kwargs):
        return self._do_logout(request)

    def get(self, request, *args, **kwargs):
        return self._do_logout(request)

    def _do_logout(self, request):
        if request.user.is_authenticated:
            logout(request)
            messages.info(request, "You have been logged out securely. See you soon!")
        return redirect('accounts:login')

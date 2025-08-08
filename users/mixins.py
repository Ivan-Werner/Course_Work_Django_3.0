from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class UserAccessMixin(LoginRequiredMixin):
    """Миксин для проверки доступа пользователей к своим данным"""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        if getattr(request.user, 'is_blocked', False):
            return redirect('users:login')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.role == 'manager':
            return queryset
        return queryset.filter(owner=self.request.user)


class ManagerAccessMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Миксин для проверки доступа менеджеров"""

    def test_func(self):
        return self.request.user.role == 'manager' or self.request.user.is_superuser

    def handle_no_permission(self):
        raise PermissionDenied("Доступ только для менеджеров")


class OwnerOrManagerMixin(LoginRequiredMixin):
    """Миксин для проверки владельца или менеджера"""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('users:login')
        if getattr(request.user, 'is_blocked', False):
            return redirect('users:login')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_superuser or self.request.user.role == 'manager':
            return queryset
        return queryset.filter(owner=self.request.user)

    def test_func(self):
        obj = self.get_object()
        return (self.request.user.is_superuser
                or self.request.user.role == 'manager'
                or obj.owner == self.request.user)


class ReadOnlyForManagerMixin:
    """Миксин для ограничения редактирования менеджерами"""

    def dispatch(self, request, *args, **kwargs):
        if request.user.role == 'manager' and request.method in ['POST', 'PUT', 'PATCH']:
            # Менеджеры могут только просматривать
            if hasattr(self, 'get_object'):
                obj = self.get_object()
                if obj.owner != request.user:
                    raise PermissionDenied("Менеджеры не могут редактировать чужие данные")
        return super().dispatch(request, *args, **kwargs)

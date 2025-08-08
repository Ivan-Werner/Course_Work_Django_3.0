import os

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.db import models
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_page
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from django.urls import reverse_lazy
from users.mixins import UserAccessMixin, OwnerOrManagerMixin, ReadOnlyForManagerMixin, ManagerAccessMixin
from utils.cache import cache_result, invalidate_mailing_cache
from dotenv import load_dotenv

from client.models import Client
from communication.models import Communication
from mailing.forms import MailingForm
from mailing.models import Mailing, MailingAttempt

load_dotenv()


class MailingListView(UserAccessMixin, ListView):
    model = Mailing
    template_name = "mailing_list.html"


@method_decorator(cache_page(60 * 15), name="dispatch")
class MailingDetailView(UserAccessMixin, DetailView):
    model = Mailing
    template_name = "mailing_detail.html"

    # @login_required
    # def disable_mailing(request, mailing_id):
    #     if not can_disable_mailings(request.user):
    #         return redirect("unauthorized")
    #     mailing = get_object_or_404(Mailing, id=mailing_id)
    #     mailing.is_active = False
    #     mailing.save()
    #     return redirect("mailing_list")


class MailingCreateView(UserAccessMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    success_url = "/"
    template_name = "mailing_form.html"

    def form_valid(self, form):
        mailing = form.save()
        mailing.owner = self.request.user
        # Инвалидируем кеш статистики
        invalidate_mailing_cache(mailing.id)
        return super().form_valid(form)


class MailingUpdateView(OwnerOrManagerMixin, ReadOnlyForManagerMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    success_url = "/"
    template_name = "mailing_form.html"


class MailingDeleteView(OwnerOrManagerMixin, ReadOnlyForManagerMixin, DeleteView):
    model = Mailing
    success_url = "/"
    template_name = "mailing_confirm_delete.html"


class SendMailingView(LoginRequiredMixin, View):
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        clients = mailing.client.all()

        if not clients.exists():
            messages.error(request, "Рассылка не имеет получателей!")
            return render(request, "result.html", {"message": "Ошибка: нет получателей"})

        client_emails = [client.email for client in clients]

        try:
            send_mail(
                subject=mailing.communication.topic,
                message=mailing.communication.links,
                from_email=os.getenv("EMAIL_HOST_USER"),
                recipient_list=client_emails,
                fail_silently=False,
            )

            # Создаем запись об успешной попытке
            MailingAttempt.objects.create(
                mailing=mailing,
                status="Успешно",
                server_response=f"Отправлено {len(client_emails)} писем"
            )

            # Обновляем статус рассылки
            if mailing.status == "Создана":
                mailing.status = "Запущена"
                mailing.first_send_time = timezone.now()
                mailing.save()

            # Инвалидируем кеш статистики
            invalidate_mailing_cache(mailing.id)

            messages.success(request, f"Рассылка успешно отправлена! ({len(client_emails)} получателей)")
        except Exception as e:
            # Создаем запись о неуспешной попытке
            MailingAttempt.objects.create(
                mailing=mailing,
                status="Не успешно",
                server_response=str(e)
            )
            messages.error(request, f"Ошибка при отправке рассылки: {str(e)}")

        return render(
            request, "result.html", {"message": "Рассылка успешно отправлена!"}
        )


class HomeView(View):
    @cache_result(timeout=300, key_prefix="home_stats")
    def get_global_statistics(self):
        """Получение глобальной статистики с кешированием"""
        return {
            "total_mailings": Mailing.objects.count(),
            "active_mailings": Mailing.objects.filter(status="Запущена").count(),
            "unique_recipients": Client.objects.values("email").distinct().count(),
            "successful_attempts": MailingAttempt.objects.filter(status="Успешно").count(),
            "failed_attempts": MailingAttempt.objects.filter(status="Не успешно").count(),
            "total_attempts": MailingAttempt.objects.count(),
        }

    @cache_result(timeout=180, key_prefix="user_stats")
    def get_user_statistics(self, user_id):
        """Получение статистики пользователя с кешированием"""
        user_mailings = Mailing.objects.filter(owner_id=user_id)
        user_attempts = MailingAttempt.objects.filter(mailing__owner_id=user_id)

        return {
            "user_total_mailings": user_mailings.count(),
            "user_successful_attempts": user_attempts.filter(status="Успешно").count(),
            "user_failed_attempts": user_attempts.filter(status="Не успешно").count(),
            "user_total_attempts": user_attempts.count(),
            "user_total_clients": Client.objects.filter(owner_id=user_id).count(),
            "user_total_communications": Communication.objects.filter(owner_id=user_id).count(),
        }

    def get(self, request):
        # Получаем глобальную статистику из кеша
        context = self.get_global_statistics()

        # Добавляем персональную статистику для авторизованных пользователей
        if request.user.is_authenticated:
            user_stats = self.get_user_statistics(request.user.id)
            context.update(user_stats)

        return render(request, "home.html", context)


class MailingAttemptListView(LoginRequiredMixin, ListView):
    model = MailingAttempt
    template_name = "mailing_attempts_list.html"
    context_object_name = "attempts"

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_superuser:
            return queryset
        else:
            return queryset.filter(mailing__owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['successful_attempts'] = self.get_queryset().filter(status="Успешно").count()
        context['failed_attempts'] = self.get_queryset().filter(status="Не успешно").count()
        context['total_attempts'] = self.get_queryset().count()
        return context


class UserStatisticsView(LoginRequiredMixin, View):
    """Детальная статистика пользователя"""
    template_name = "user_statistics.html"

    @cache_result(timeout=180, key_prefix="user_detailed_stats")
    def get_user_detailed_statistics(self, user_id):
        """Получение детальной статистики пользователя с кешированием"""
        user_mailings = Mailing.objects.filter(owner_id=user_id)
        user_attempts = MailingAttempt.objects.filter(mailing__owner_id=user_id)

        # Статистика рассылок
        total_user_mailings = user_mailings.count()
        active_user_mailings = user_mailings.filter(status="Запущена").count()
        created_user_mailings = user_mailings.filter(status="Создана").count()
        completed_user_mailings = user_mailings.filter(status="Завершена").count()

        # Статистика попыток
        successful_user_attempts = user_attempts.filter(status="Успешно").count()
        failed_user_attempts = user_attempts.filter(status="Не успешно").count()
        total_user_attempts = user_attempts.count()

        # Статистика клиентов и сообщений
        total_user_clients = Client.objects.filter(owner_id=user_id).count()
        total_user_communications = Communication.objects.filter(owner_id=user_id).count()

        # Процент успешности
        success_rate = 0
        if total_user_attempts > 0:
            success_rate = (successful_user_attempts / total_user_attempts) * 100

        return {
            'total_user_mailings': total_user_mailings,
            'active_user_mailings': active_user_mailings,
            'created_user_mailings': created_user_mailings,
            'completed_user_mailings': completed_user_mailings,
            'successful_user_attempts': successful_user_attempts,
            'failed_user_attempts': failed_user_attempts,
            'total_user_attempts': total_user_attempts,
            'total_user_clients': total_user_clients,
            'total_user_communications': total_user_communications,
            'total_sent_emails': successful_user_attempts,
            'success_rate': round(success_rate, 2),
        }

    def get(self, request):
        # Получаем основную статистику из кеша
        context = self.get_user_detailed_statistics(request.user.id)

        # Получаем динамические данные (не кешируем)
        user_attempts = MailingAttempt.objects.filter(mailing__owner=request.user)
        user_mailings = Mailing.objects.filter(owner=request.user)

        # Последние попытки рассылок
        recent_attempts = user_attempts.order_by('-timestamp')[:10]

        # Популярные рассылки (по количеству попыток)
        popular_mailings = user_mailings.annotate(
            attempt_count=models.Count('attempts')
        ).order_by('-attempt_count')[:5]

        context.update({
            'recent_attempts': recent_attempts,
            'popular_mailings': popular_mailings,
        })

        return render(request, self.template_name, context)


class MailingDisableView(ManagerAccessMixin, UpdateView):
    """Отключение рассылок менеджерами"""
    model = Mailing
    fields = ['status']
    template_name = "mailing_disable.html"
    success_url = reverse_lazy("mailing:mailing_list")

    def form_valid(self, form):
        mailing = form.instance
        form.instance.status = "Завершена"
        messages.success(self.request, f"Рассылка '{mailing.communication.topic}' отключена")
        return super().form_valid(form)

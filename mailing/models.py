from django.db import models

from client.models import Client
from communication.models import Communication
from users.models import User


class Mailing(models.Model):
    status_choice = [
        ("Создана", "Создана"),
        ("Запущена", "Запущена"),
        ("Завершена", "Завершена"),
    ]
    first_send_time = models.DateField(
        null=True, blank=True, verbose_name="Начало рассылки"
    )
    end_time = models.DateField(
        null=True, blank=True, verbose_name="Окончание рассылки"
    )
    status = models.CharField(
        max_length=20, choices=status_choice, default="Создана", verbose_name="Статус"
    )
    communication = models.ForeignKey(
        Communication, on_delete=models.CASCADE, verbose_name="Сообщение"
    )
    client = models.ManyToManyField(Client, verbose_name="Клиенты")
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
        help_text="Дата создания продукта",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Дата последнего изменения",
        help_text="Дата последнего изменения продукта",
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="mailings",
        verbose_name="Владелец",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"
        permissions = [
            ("can_view_all_mailings", "Может просматривать все рассылки"),
            ("can_edit_all_mailings", "Может редактировать все рассылки"),
            ("can_delete_all_mailings", "Может удалять все рассылки"),
            ("can_disable_mailings", "Может отключать рассылки"),
        ]

    def __str__(self):
        return f"Рассылка: {self.communication.topic} - {self.status}"


class MailingAttempt(models.Model):
    status_choice = [
        ("Успешно", "Успешно"),
        ("Не успешно", "Не успешно"),
    ]

    timestamp = models.DateTimeField(
        auto_now_add=True, verbose_name="Дата и время попытки"
    )
    status = models.CharField(
        max_length=20, choices=status_choice, verbose_name="Статус "
    )
    server_response = models.TextField(verbose_name="Ответ почтового сервера")
    mailing = models.ForeignKey(
        Mailing,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Рассылка",
    )

    class Meta:
        verbose_name = "Попытка рассылки"
        verbose_name_plural = "Попытки рассылки"

    def __str__(self):
        return f"{self.timestamp} - {self.status}"


# class EmailStatistics(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE)
#     successful_attempts = models.IntegerField(default=0)
#     failed_attempts = models.IntegerField(default=0)
#     total_sent = models.IntegerField(default=0)
#
#     class Metta:
#         verbose_name = "Статистика рассылки"
#         verbose_name_plural = "Статистики рассылки"
#
#     def __str__(self):
#         return f"Статистика для {self.user.email}"

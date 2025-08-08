from django.contrib import admin

from mailing.models import Mailing, MailingAttempt


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    list_display = [field.name for field in Mailing._meta.fields]
    search_fields = (
        "first_send_time",
        "end_time",
        "status",
    )


@admin.register(MailingAttempt)
class MailingAttemptAdmin(admin.ModelAdmin):
    list_display = ["timestamp", "status", "mailing", "server_response"]
    list_filter = ["status", "timestamp"]
    search_fields = ["mailing__communication__topic", "server_response"]
    readonly_fields = ["timestamp"]

    def has_add_permission(self, request):
        return False  # Запрещаем создание попыток вручную

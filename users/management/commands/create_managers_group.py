from django.core.management import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from mailing.models import Mailing
from communication.models import Communication
from client.models import Client


class Command(BaseCommand):
    help = 'Создает группу "Менеджеры" с соответствующими правами'

    def handle(self, *args, **options):
        # Создаем группу "Менеджеры"
        managers_group, created = Group.objects.get_or_create(name="Менеджеры")
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('Группа "Менеджеры" создана успешно')
            )
        else:
            self.stdout.write(
                self.style.WARNING('Группа "Менеджеры" уже существует')
            )

        # Получаем права для рассылок
        mailing_content_type = ContentType.objects.get_for_model(Mailing)
        mailing_permissions = Permission.objects.filter(
            content_type=mailing_content_type,
            codename__in=[
                'can_view_all_mailings',
                'can_edit_all_mailings',
                'can_delete_all_mailings',
                'can_disable_mailings',
            ]
        )

        # Получаем права для сообщений
        communication_content_type = ContentType.objects.get_for_model(Communication)
        communication_permissions = Permission.objects.filter(
            content_type=communication_content_type,
            codename__in=[
                'can_view_all_communications',
                'can_edit_all_communications',
                'can_delete_all_communications',
            ]
        )

        # Получаем права для клиентов
        client_content_type = ContentType.objects.get_for_model(Client)
        client_permissions = Permission.objects.filter(
            content_type=client_content_type,
            codename__in=[
                'can_view_all_clients',
                'can_edit_all_clients',
                'can_delete_all_clients',
            ]
        )

        # Добавляем все права к группе
        all_permissions = list(mailing_permissions) + list(communication_permissions) + list(client_permissions)
        
        for permission in all_permissions:
            managers_group.permissions.add(permission)

        self.stdout.write(
            self.style.SUCCESS(f'Добавлено {len(all_permissions)} прав к группе "Менеджеры"')
        )

        # Выводим информацию о правах
        self.stdout.write('\nПрава группы "Менеджеры":')
        for permission in managers_group.permissions.all():
            self.stdout.write(f'  - {permission.name} ({permission.codename})') 
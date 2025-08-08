import os
from django.core.management import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from mailing.models import Mailing, MailingAttempt
from utils.cache import invalidate_mailing_cache


class Command(BaseCommand):
    help = 'Отправка рассылок через командную строку'

    def add_arguments(self, parser):
        parser.add_argument(
            '--mailing-id',
            type=int,
            help='ID конкретной рассылки для отправки'
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Отправить все активные рассылки'
        )

    def handle(self, *args, **options):
        mailing_id = options.get('mailing_id')
        send_all = options.get('all')

        if mailing_id:
            # Отправка конкретной рассылки
            try:
                mailing = Mailing.objects.get(pk=mailing_id)
                self.send_single_mailing(mailing)
            except Mailing.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Рассылка с ID {mailing_id} не найдена')
                )
        elif send_all:
            # Отправка всех активных рассылок
            active_mailings = Mailing.objects.filter(status="Создана")
            if not active_mailings.exists():
                self.stdout.write(
                    self.style.WARNING('Нет активных рассылок для отправки')
                )
                return

            self.stdout.write(f'Найдено {active_mailings.count()} активных рассылок')
            for mailing in active_mailings:
                self.send_single_mailing(mailing)
        else:
            self.stdout.write(
                self.style.ERROR('Укажите --mailing-id или --all для отправки рассылок')
            )

    def send_single_mailing(self, mailing):
        """Отправка одной рассылки"""
        clients = mailing.client.all()

        if not clients.exists():
            self.stdout.write(
                self.style.WARNING(f'Рассылка "{mailing.communication.topic}" не имеет получателей')
            )
            return

        client_emails = [client.email for client in clients]
        
        try:
            # Отправка email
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

            # Инвалидируем кеш
            invalidate_mailing_cache(mailing.id)

            self.stdout.write(
                self.style.SUCCESS(
                    f'Рассылка "{mailing.communication.topic}" успешно отправлена! '
                    f'({len(client_emails)} получателей)'
                )
            )

        except Exception as e:
            # Создаем запись о неуспешной попытке
            MailingAttempt.objects.create(
                mailing=mailing,
                status="Не успешно",
                server_response=str(e)
            )
            
            self.stdout.write(
                self.style.ERROR(
                    f'Ошибка при отправке рассылки "{mailing.communication.topic}": {str(e)}'
                )
            ) 
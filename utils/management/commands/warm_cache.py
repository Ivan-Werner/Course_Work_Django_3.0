from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from mailing.models import Mailing, MailingAttempt
from client.models import Client
from communication.models import Communication
from utils.cache import cache_statistics, get_cached_statistics

User = get_user_model()


class Command(BaseCommand):
    help = 'Предварительное заполнение кеша'

    def add_arguments(self, parser):
        parser.add_argument(
            '--statistics',
            action='store_true',
            help='Заполнить кеш статистики',
        )
        parser.add_argument(
            '--users',
            action='store_true',
            help='Заполнить кеш данных пользователей',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Заполнить весь кеш',
        )

    def handle(self, *args, **options):
        if options['all'] or options['statistics']:
            self.warm_statistics_cache()
        
        if options['all'] or options['users']:
            self.warm_users_cache()
        
        self.stdout.write(
            self.style.SUCCESS('Кеш успешно заполнен')
        )

    def warm_statistics_cache(self):
        """Заполнение кеша статистики"""
        self.stdout.write('Заполнение кеша статистики...')
        
        # Глобальная статистика
        stats_data = {
            'total_mailings': Mailing.objects.count(),
            'active_mailings': Mailing.objects.filter(status="Запущена").count(),
            'total_clients': Client.objects.count(),
            'total_communications': Communication.objects.count(),
            'successful_attempts': MailingAttempt.objects.filter(status="Успешно").count(),
            'failed_attempts': MailingAttempt.objects.filter(status="Не успешно").count(),
        }
        
        cache_statistics(stats_data)
        self.stdout.write('  ✓ Глобальная статистика')
        
        # Статистика по пользователям
        for user in User.objects.filter(is_active=True):
            user_mailings = Mailing.objects.filter(owner=user)
            user_attempts = MailingAttempt.objects.filter(mailing__owner=user)
            
            user_stats = {
                'user_total_mailings': user_mailings.count(),
                'user_successful_attempts': user_attempts.filter(status="Успешно").count(),
                'user_failed_attempts': user_attempts.filter(status="Не успешно").count(),
                'user_total_attempts': user_attempts.count(),
                'user_total_clients': Client.objects.filter(owner=user).count(),
                'user_total_communications': Communication.objects.filter(owner=user).count(),
            }
            
            # Кешируем статистику пользователя
            from utils.cache import cache_user_data
            cache_user_data(user.id, user_stats)
        
        self.stdout.write(f'  ✓ Статистика для {User.objects.filter(is_active=True).count()} пользователей')

    def warm_users_cache(self):
        """Заполнение кеша данных пользователей"""
        self.stdout.write('Заполнение кеша данных пользователей...')
        
        for user in User.objects.filter(is_active=True):
            user_data = {
                'email': user.email,
                'role': user.role,
                'is_blocked': user.is_blocked,
                'date_joined': user.date_joined.isoformat(),
            }
            
            from utils.cache import cache_user_data
            cache_user_data(user.id, user_data)
        
        self.stdout.write(f'  ✓ Данные для {User.objects.filter(is_active=True).count()} пользователей') 
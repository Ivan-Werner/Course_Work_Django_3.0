from django.core.management.base import BaseCommand
from django.core.cache import cache
from django.conf import settings


class Command(BaseCommand):
    help = 'Очистка кеша приложения'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Очистить весь кеш',
        )
        parser.add_argument(
            '--pattern',
            type=str,
            help='Очистить кеш по паттерну',
        )
        parser.add_argument(
            '--cache-alias',
            type=str,
            default='default',
            help='Алиас кеша для очистки',
        )

    def handle(self, *args, **options):
        cache_alias = options['cache_alias']
        
        if options['all']:
            # Очищаем весь кеш
            cache.clear(cache_alias=cache_alias)
            self.stdout.write(
                self.style.SUCCESS(f'Весь кеш ({cache_alias}) успешно очищен')
            )
        elif options['pattern']:
            # Очищаем кеш по паттерну
            pattern = options['pattern']
            if hasattr(cache, 'delete_pattern'):
                cache.delete_pattern(f"*{pattern}*")
                self.stdout.write(
                    self.style.SUCCESS(f'Кеш с паттерном "{pattern}" очищен')
                )
            else:
                self.stdout.write(
                    self.style.WARNING('Удаление по паттерну не поддерживается для данного бэкенда кеша')
                )
        else:
            # Очищаем основные ключи кеша
            keys_to_clear = [
                'statistics:global',
                'home_stats',
                'user_stats',
                'user_detailed_stats',
            ]
            
            cleared_count = 0
            for key in keys_to_clear:
                if cache.delete(key, cache_alias=cache_alias):
                    cleared_count += 1
            
            self.stdout.write(
                self.style.SUCCESS(f'Очищено {cleared_count} ключей кеша')
            ) 
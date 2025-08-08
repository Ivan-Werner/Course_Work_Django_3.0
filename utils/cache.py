from django.core.cache import cache
from django.conf import settings
from functools import wraps
import hashlib
import json


def cache_key_generator(*args, **kwargs):
    """Генератор ключей кеша на основе аргументов"""
    key_parts = [str(arg) for arg in args]
    key_parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
    key_string = "|".join(key_parts)
    return hashlib.md5(key_string.encode()).hexdigest()


def cache_result(timeout=300, key_prefix="", cache_alias="default"):
    """Декоратор для кеширования результатов функций"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Генерируем ключ кеша
            cache_key = f"{key_prefix}:{func.__name__}:{cache_key_generator(*args, **kwargs)}"
            
            # Пытаемся получить результат из кеша
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Выполняем функцию и кешируем результат
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout=timeout)
            return result
        return wrapper
    return decorator


def cache_model_queryset(model_class, timeout=300, key_prefix=""):
    """Декоратор для кеширования QuerySet моделей"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Генерируем ключ кеша
            cache_key = f"{key_prefix}:{model_class.__name__}:{func.__name__}:{cache_key_generator(*args, **kwargs)}"
            
            # Пытаемся получить результат из кеша
            cached_result = cache.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Выполняем функцию и кешируем результат
            result = func(*args, **kwargs)
            cache.set(cache_key, result, timeout=timeout)
            return result
        return wrapper
    return decorator


def invalidate_cache_pattern(pattern):
    """Инвалидация кеша по паттерну"""
    if hasattr(settings, 'CACHES') and 'default' in settings.CACHES:
        if 'redis' in settings.CACHES['default']['BACKEND'].lower():
            if hasattr(cache, 'delete_pattern'):
                cache.delete_pattern(f"*{pattern}*")


def cache_user_data(user_id, data, timeout=300):
    """Кеширование данных пользователя."""
    cache_key = f"user_data:{user_id}"
    cache.set(cache_key, data, timeout=timeout)


def get_cached_user_data(user_id):
    """Получение кешированных данных пользователя."""
    cache_key = f"user_data:{user_id}"
    return cache.get(cache_key)


def cache_statistics(stats_data, timeout=600):
    """Кеширование статистики."""
    cache_key = "statistics:global"
    cache.set(cache_key, stats_data, timeout=timeout)


def get_cached_statistics():
    """Получение кешированной статистики."""
    cache_key = "statistics:global"
    return cache.get(cache_key)


def cache_mailing_attempts(mailing_id, attempts, timeout=300):
    """Кеширование попыток рассылки"""
    cache_key = f"mailing_attempts:{mailing_id}"
    cache.set(cache_key, attempts, timeout=timeout)


def get_cached_mailing_attempts(mailing_id):
    """Получение кешированных попыток рассылки"""
    cache_key = f"mailing_attempts:{mailing_id}"
    return cache.get(cache_key)


def invalidate_mailing_cache(mailing_id):
    """ Инвалидация кеша рассылки ."""
    cache.delete(f"mailing_attempts:{mailing_id}")
    if hasattr(cache, 'delete_pattern'):
        cache.delete_pattern(f"*mailing:{mailing_id}*")


def cache_template(template_name, content, timeout=3600):
    """ Кеширование шаблонов. """
    cache_key = f"template:{template_name}"
    cache.set(cache_key, content, timeout=timeout)


def get_cached_template(template_name):
    """ Получение кешированного шаблона. """
    cache_key = f"template:{template_name}"
    return cache.get(cache_key) 
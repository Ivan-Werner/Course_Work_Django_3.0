from django.core.cache import cache
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
import hashlib
import json


class CacheMiddleware(MiddlewareMixin):
    """Middleware для кеширования HTTP-ответов"""
    
    def process_request(self, request):
        # Пропускаем кеширование для POST, PUT, DELETE запросов
        if request.method not in ['GET', 'HEAD']:
            return None
        
        # Пропускаем кеширование для авторизованных пользователей на определенных страницах
        if request.user.is_authenticated:
            if any(path in request.path for path in ['/mailing/statistics/', '/mailing/attempts/']):
                return None
        
        # Генерируем ключ кеша
        cache_key = self._generate_cache_key(request)
        
        # Пытаемся получить ответ из кеша
        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return cached_response
        
        return None
    
    def process_response(self, request, response):
        # Кешируем только успешные GET-запросы
        if (request.method == 'GET' and 
            response.status_code == 200 and 
            not request.user.is_authenticated):
            
            cache_key = self._generate_cache_key(request)
            cache.set(cache_key, response, timeout=300)  # 5 минут
        
        return response
    
    def _generate_cache_key(self, request):
        """Генерация ключа кеша на основе URL и параметров"""
        key_parts = [
            request.path,
            request.GET.urlencode(),
            request.META.get('HTTP_ACCEPT_LANGUAGE', ''),
        ]
        key_string = '|'.join(key_parts)
        return f"http_cache:{hashlib.md5(key_string.encode()).hexdigest()}"


class UserCacheMiddleware(MiddlewareMixin):
    """Middleware для кеширования данных пользователей"""
    
    def process_request(self, request):
        if request.user.is_authenticated:
            # Кешируем данные пользователя
            user_cache_key = f"user_data:{request.user.id}"
            cached_user_data = cache.get(user_cache_key)
            
            if cached_user_data is None:
                # Если данных нет в кеше, создаем их
                user_data = {
                    'email': request.user.email,
                    'role': request.user.role,
                    'is_blocked': request.user.is_blocked,
                }
                cache.set(user_cache_key, user_data, timeout=600)  # 10 минут
        
        return None


class StaticCacheMiddleware(MiddlewareMixin):
    """Middleware для кеширования статических ресурсов"""
    
    def process_response(self, request, response):
        # Добавляем заголовки кеширования для статических файлов
        if request.path.startswith('/static/') or request.path.startswith('/media/'):
            response['Cache-Control'] = 'public, max-age=31536000'  # 1 год
            response['Expires'] = 'Thu, 31 Dec 2037 23:55:55 GMT'
        
        return response 
import time

class ResponseTimeMiddleware:
    """Middleware для измерения времени загрузки каждой страницы"""
    
    def process_request(self, request, spider):
        # Запоминаем время начала запроса
        request.meta['start_time'] = time.time()
    
    def process_response(self, request, response, spider):
        # Считаем и логируем время ответа
        if 'start_time' in request.meta:
            elapsed = time.time() - request.meta['start_time']
            spider.logger.info(f"Данный URL {response.url} загружен за {elapsed:.2f} сек")
        return response
    
    def process_exception(self, request, exception, spider):
        # Если ошибка — тоже пишем
        spider.logger.error(f"❌ Ошибка при запросе {request.url}: {exception}")
        return None
# Scrapy settings for alkoteka_parser project

BOT_NAME = "alkoteka_parser"
SPIDER_MODULES = ["alkoteka_parser.spiders"]
NEWSPIDER_MODULE = "alkoteka_parser.spiders"

# Производительность
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 1

# Кодировка
FEED_EXPORT_ENCODING = "utf-8"

# Отключаем robots.txt, так как работаем с API
ROBOTSTXT_OBEY = False

# Заголовки по умолчанию
DEFAULT_REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
}

# Middleware
DOWNLOADER_MIDDLEWARES = {
    'alkoteka_parser.middlewares.ResponseTimeMiddleware': 300,
}

# Эпическая битва прокси 
# Код закомментирован, но оставлен как артефакт
# DOWNLOADER_MIDDLEWARES.update({
#     'rotating_proxies.middlewares.RotatingProxyMiddleware': 350,
# })
# ROTATING_PROXY_LIST_PATH = 'proxy-list.txt'
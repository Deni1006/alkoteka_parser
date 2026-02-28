import scrapy
import json
from urllib.parse import urlencode
import time
from alkoteka_parser.items import AlkotekaItem

class AlkoSpider(scrapy.Spider):
    name = "alko"
    
    start_categories = [
        'slaboalkogolnye-napitki-2',
        'pivo-1',
        'viski',
    ]
    
    # UUID Краснодара (твой)
    KRASNODAR_UUID = '4a70f9e0-46ae-11e7-83ff-00155d026416'
    
    API_URL = 'https://alkoteka.com/web-api/v1/product'
    
    # Куки
    cookies = {
        'alkoteka_locality': '{"uuid":"4a70f9e0-46ae-11e7-83ff-00155d026416","name":"Краснодар","slug":"krasnodar","longitude":"38.975996","latitude":"45.040216","accented":true}',
        '_ym_uid': '1772212760376344861',
        '_ym_d': '1772212760',
        '_ym_isad': '2',
        'alkoteka_age_confirm': 'true',
        'alkoteka_geo': 'true',
        'alkoteka_cookies': 'true',
    }
    
    def start_requests(self):
        for category_slug in self.start_categories:
            params = {
                'city_uuid': self.KRASNODAR_UUID,
                'page': 1,
                'per_page': 20,
                'root_category_slug': category_slug
            }
            url = f"{self.API_URL}?{urlencode(params)}"
            
            yield scrapy.Request(
                url, 
                callback=self.parse,
                cookies=self.cookies,  
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36',
                    'Accept': 'application/json, text/plain, */*',
                    'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Referer': 'https://alkoteka.com/',
                    'Origin': 'https://alkoteka.com',
                    'sec-ch-ua': '"Google Chrome";v="145", "Chromium";v="145", "Not:A-Brand";v="99"',
                    'sec-ch-ua-mobile': '?0',
                    'sec-ch-ua-platform': '"Windows"',
                },
                meta={
                    'category_slug': category_slug,
                    'page': 1,
                    'per_page': 20
                }
            )
    
    def parse(self, response):
        self.logger.info(f"Статус ответа: {response.status}")
        
        # Пробуем распарсить JSON
        try:
            data = json.loads(response.text)
        except:
            self.logger.error(f"Не удалось распарсить JSON: {response.text[:200]}")
            return
        
        # Проверяем success
        if not data.get('success'):
            self.logger.error(f"API вернул success=false: {data}")
            return
        
        products = data.get('results', [])
        meta = data.get('meta', {})
        
        self.logger.info(f"Найдено товаров: {len(products)} в категории {response.meta['category_slug']}")
        
        current_page = meta.get('current_page', 1)
        has_more = meta.get('has_more_pages', False)
        category_slug = response.meta['category_slug']
        
        for product in products:
            item = self.parse_product(product, category_slug)
            yield item
        
        if has_more:
            next_page = current_page + 1
            params = {
                'city_uuid': self.KRASNODAR_UUID,
                'page': next_page,
                'per_page': response.meta['per_page'],
                'root_category_slug': category_slug
            }
            next_url = f"{self.API_URL}?{urlencode(params)}"
            
            yield scrapy.Request(
                next_url,
                callback=self.parse,
                cookies=self.cookies,
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'application/json, text/plain, */*',
                },
                meta={
                    'category_slug': category_slug,
                    'page': next_page,
                    'per_page': response.meta['per_page']
                }
            )
    
    def parse_product(self, product, category_slug):
        item = AlkotekaItem()
        
        item['timestamp'] = int(time.time())
        item['RPC'] = str(product.get('vendor_code', product.get('uuid', '')))
        item['url'] = product.get('product_url', '')
        
        title = product.get('name', '')
        subname = product.get('subname', '')
        if subname and subname not in title:
            title = f"{title}, {subname}"
        item['title'] = title
        
        tags = []
        if product.get('action_labels'):
            for label in product['action_labels']:
                if label.get('title'):
                    tags.append(label['title'])
        if product.get('new'):
            tags.append('Новинка')
        if product.get('recomended'):
            tags.append('Рекомендуем')
        item['marketing_tags'] = tags
        
        item['brand'] = ''
        
        category = product.get('category', {})
        if category and category.get('name'):
            item['section'] = [category['name']]
        else:
            item['section'] = [category_slug.replace('-', ' ').title()]
        
        current_price = float(product.get('price', 0))
        prev_price = product.get('prev_price')
        if prev_price is None:
            original_price = current_price
        else:
            original_price = float(prev_price)
        
        sale_tag = ""
        if original_price > current_price and original_price > 0:
            discount = int((1 - current_price/original_price) * 100)
            sale_tag = f"Скидка {discount}%"
        
        item['price_data'] = {
            'current': current_price,
            'original': original_price,
            'sale_tag': sale_tag
        }
        
        in_stock = product.get('available', False)
        count = product.get('quantity_total', 0)
        
        item['stock'] = {
            'in_stock': in_stock,
            'count': count if count else 0
        }
        
        main_image = product.get('image_url', '')
        item['assets'] = {
            'main_image': main_image,
            'set_images': [],
            'view360': [],
            'video': []
        }
        
        metadata = {}
        if product.get('vendor_code'):
            metadata['Артикул'] = str(product['vendor_code'])
        
        filter_labels = product.get('filter_labels', [])
        for label in filter_labels:
            filter_name = label.get('filter', '').replace('_', ' ').title()
            filter_value = label.get('title', '')
            
            name_mapping = {
                'obem': 'Объем',
                'alcohol': 'Крепость',
                'country': 'Страна',
                'type': 'Тип'
            }
            display_name = name_mapping.get(label.get('filter', ''), filter_name)
            
            if display_name and filter_value:
                metadata[display_name] = filter_value
        
        metadata['__description'] = ''
        item['metadata'] = metadata
        item['variants'] = 0
        
        return item
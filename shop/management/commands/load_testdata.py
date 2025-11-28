"""
Management command to load test data for the shop
Creates categories, products, reviews, and test users
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from shop.models import Category, Product, ProductImage, Specification, Review
from users.models import Profile
from decimal import Decimal
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Load test data for the shop (categories, products, users, reviews)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting to load test data...'))

        # Create test users
        self.create_test_users()

        # Create categories
        categories = self.create_categories()

        # Create products
        products = self.create_products(categories)

        # Create reviews
        self.create_reviews(products)

        self.stdout.write(self.style.SUCCESS('\n' + '='*60))
        self.stdout.write(self.style.SUCCESS('Test data loaded successfully!'))
        self.stdout.write(self.style.SUCCESS('='*60))
        self.stdout.write(self.style.SUCCESS('\nCreated:'))
        self.stdout.write(self.style.SUCCESS(f'  - {User.objects.filter(is_superuser=False).count()} test users'))
        self.stdout.write(self.style.SUCCESS(f'  - {Category.objects.count()} categories'))
        self.stdout.write(self.style.SUCCESS(f'  - {Product.objects.count()} products'))
        self.stdout.write(self.style.SUCCESS(f'  - {Review.objects.count()} reviews'))
        self.stdout.write(self.style.SUCCESS('\nTest users credentials:'))
        self.stdout.write(self.style.SUCCESS('  Email: user1@example.com, user2@example.com, user3@example.com'))
        self.stdout.write(self.style.SUCCESS('  Password: 123456'))

    def create_test_users(self):
        """Create test users with password 123456"""
        self.stdout.write('Creating test users...')

        test_users = [
            {'username': 'buyer1', 'email': 'user1@example.com', 'first_name': 'Иван', 'last_name': 'Иванов'},
            {'username': 'buyer2', 'email': 'user2@example.com', 'first_name': 'Петр', 'last_name': 'Петров'},
            {'username': 'buyer3', 'email': 'user3@example.com', 'first_name': 'Мария', 'last_name': 'Сидорова'},
            {'username': 'buyer4', 'email': 'user4@example.com', 'first_name': 'Анна', 'last_name': 'Смирнова'},
            {'username': 'buyer5', 'email': 'user5@example.com', 'first_name': 'Дмитрий', 'last_name': 'Козлов'},
        ]

        for user_data in test_users:
            if not User.objects.filter(email=user_data['email']).exists():
                user = User.objects.create_user(
                    username=user_data['username'],
                    email=user_data['email'],
                    password='123456',
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name']
                )
                # Create profile if doesn't exist
                if not hasattr(user, 'profile'):
                    Profile.objects.create(
                        user=user,
                        phone=f'+7900{random.randint(1000000, 9999999)}'
                    )
                self.stdout.write(f'  Created user: {user.email}')

    def create_categories(self):
        """Create product categories"""
        self.stdout.write('\nCreating categories...')

        categories_data = [
            {
                'name': 'Электроника',
                'slug': 'electronics',
                'subcategories': [
                    {'name': 'Смартфоны', 'slug': 'smartphones'},
                    {'name': 'Ноутбуки', 'slug': 'laptops'},
                    {'name': 'Наушники', 'slug': 'headphones'},
                ]
            },
            {
                'name': 'Одежда',
                'slug': 'clothing',
                'subcategories': [
                    {'name': 'Футболки', 'slug': 'tshirts'},
                    {'name': 'Джинсы', 'slug': 'jeans'},
                ]
            },
            {
                'name': 'Бытовая техника',
                'slug': 'appliances',
                'subcategories': [
                    {'name': 'Пылесосы', 'slug': 'vacuums'},
                    {'name': 'Холодильники', 'slug': 'refrigerators'},
                ]
            },
        ]

        created_categories = []

        for cat_data in categories_data:
            # Create parent category
            category, created = Category.objects.get_or_create(
                slug=cat_data['slug'],
                defaults={
                    'name': cat_data['name'],
                    'is_active': True,
                    'sort_index': 0,
                }
            )
            if created:
                self.stdout.write(f'  Created category: {category.name}')
            created_categories.append(category)

            # Create subcategories
            for subcat_data in cat_data.get('subcategories', []):
                subcategory, created = Category.objects.get_or_create(
                    slug=subcat_data['slug'],
                    defaults={
                        'name': subcat_data['name'],
                        'parent': category,
                        'is_active': True,
                        'sort_index': 0,
                    }
                )
                if created:
                    self.stdout.write(f'    Created subcategory: {subcategory.name}')
                created_categories.append(subcategory)

        return created_categories

    def create_products(self, categories):
        """Create test products"""
        self.stdout.write('\nCreating products...')

        products_data = [
            # Smartphones
            {
                'name': 'iPhone 15 Pro',
                'slug': 'iphone-15-pro',
                'category_slug': 'smartphones',
                'description': 'Новейший флагманский смартфон от Apple с титановым корпусом',
                'full_description': 'iPhone 15 Pro оснащен процессором A17 Pro, камерой 48 МП и дисплеем Super Retina XDR.',
                'price': Decimal('89990.00'),
                'count': 50,
                'manufacturer': 'Apple',
                'is_limited': False,
                'specifications': [
                    {'name': 'Процессор', 'value': 'A17 Pro'},
                    {'name': 'Память', 'value': '256 GB'},
                    {'name': 'Камера', 'value': '48 MP'},
                ],
                'sort_index': 10,
            },
            {
                'name': 'Samsung Galaxy S24 Ultra',
                'slug': 'samsung-s24-ultra',
                'category_slug': 'smartphones',
                'description': 'Флагманский смартфон Samsung с 200 МП камерой',
                'full_description': 'Galaxy S24 Ultra с процессором Snapdragon 8 Gen 3 и стилусом S Pen.',
                'price': Decimal('94990.00'),
                'count': 30,
                'manufacturer': 'Samsung',
                'is_limited': True,
                'specifications': [
                    {'name': 'Процессор', 'value': 'Snapdragon 8 Gen 3'},
                    {'name': 'Память', 'value': '512 GB'},
                    {'name': 'Камера', 'value': '200 MP'},
                ],
                'sort_index': 9,
            },
            {
                'name': 'Xiaomi 14 Pro',
                'slug': 'xiaomi-14-pro',
                'category_slug': 'smartphones',
                'description': 'Мощный смартфон с камерой Leica',
                'full_description': 'Xiaomi 14 Pro оснащен процессором Snapdragon 8 Gen 3 и камерой Leica.',
                'price': Decimal('69990.00'),
                'count': 100,
                'manufacturer': 'Xiaomi',
                'is_limited': False,
                'specifications': [
                    {'name': 'Процессор', 'value': 'Snapdragon 8 Gen 3'},
                    {'name': 'Память', 'value': '256 GB'},
                    {'name': 'Камера', 'value': '50 MP Leica'},
                ],
                'sort_index': 8,
            },
            # Laptops
            {
                'name': 'MacBook Pro 16" M3 Max',
                'slug': 'macbook-pro-16-m3',
                'category_slug': 'laptops',
                'description': 'Профессиональный ноутбук для разработчиков и дизайнеров',
                'full_description': 'MacBook Pro 16" с процессором M3 Max, 36 GB RAM и дисплеем Liquid Retina XDR.',
                'price': Decimal('299990.00'),
                'count': 15,
                'manufacturer': 'Apple',
                'is_limited': True,
                'specifications': [
                    {'name': 'Процессор', 'value': 'Apple M3 Max'},
                    {'name': 'RAM', 'value': '36 GB'},
                    {'name': 'SSD', 'value': '1 TB'},
                    {'name': 'Дисплей', 'value': '16.2" Liquid Retina XDR'},
                ],
                'sort_index': 7,
            },
            {
                'name': 'ASUS ROG Zephyrus G16',
                'slug': 'asus-rog-zephyrus-g16',
                'category_slug': 'laptops',
                'description': 'Игровой ноутбук с RTX 4090',
                'full_description': 'Мощный игровой ноутбук с процессором Intel i9 и видеокартой RTX 4090.',
                'price': Decimal('249990.00'),
                'count': 10,
                'manufacturer': 'ASUS',
                'is_limited': True,
                'specifications': [
                    {'name': 'Процессор', 'value': 'Intel Core i9-14900HX'},
                    {'name': 'RAM', 'value': '32 GB'},
                    {'name': 'GPU', 'value': 'NVIDIA RTX 4090'},
                    {'name': 'SSD', 'value': '2 TB'},
                ],
                'sort_index': 6,
            },
            {
                'name': 'Lenovo ThinkPad X1 Carbon',
                'slug': 'lenovo-thinkpad-x1',
                'category_slug': 'laptops',
                'description': 'Бизнес-ноутбук для профессионалов',
                'full_description': 'Легкий и надежный бизнес-ноутбук с процессором Intel i7.',
                'price': Decimal('159990.00'),
                'count': 25,
                'manufacturer': 'Lenovo',
                'is_limited': False,
                'specifications': [
                    {'name': 'Процессор', 'value': 'Intel Core i7-1365U'},
                    {'name': 'RAM', 'value': '16 GB'},
                    {'name': 'SSD', 'value': '512 GB'},
                    {'name': 'Вес', 'value': '1.12 kg'},
                ],
                'sort_index': 5,
            },
            # Headphones
            {
                'name': 'AirPods Pro 2',
                'slug': 'airpods-pro-2',
                'category_slug': 'headphones',
                'description': 'Беспроводные наушники с активным шумоподавлением',
                'full_description': 'AirPods Pro 2 с улучшенным чипом H2 и пространственным звуком.',
                'price': Decimal('24990.00'),
                'count': 200,
                'manufacturer': 'Apple',
                'is_limited': False,
                'specifications': [
                    {'name': 'Тип', 'value': 'Беспроводные TWS'},
                    {'name': 'Шумоподавление', 'value': 'Активное ANC'},
                    {'name': 'Время работы', 'value': '6 часов'},
                ],
                'sort_index': 4,
            },
            {
                'name': 'Sony WH-1000XM5',
                'slug': 'sony-wh-1000xm5',
                'category_slug': 'headphones',
                'description': 'Премиальные накладные наушники с лучшим шумоподавлением',
                'full_description': 'Sony WH-1000XM5 с 8 микрофонами для шумоподавления и LDAC.',
                'price': Decimal('29990.00'),
                'count': 80,
                'manufacturer': 'Sony',
                'is_limited': False,
                'specifications': [
                    {'name': 'Тип', 'value': 'Накладные беспроводные'},
                    {'name': 'Шумоподавление', 'value': 'Активное ANC'},
                    {'name': 'Время работы', 'value': '30 часов'},
                    {'name': 'Кодек', 'value': 'LDAC'},
                ],
                'sort_index': 3,
            },
            # T-shirts
            {
                'name': 'Футболка Nike Sportswear',
                'slug': 'nike-tshirt-black',
                'category_slug': 'tshirts',
                'description': 'Классическая черная футболка Nike',
                'full_description': 'Хлопковая футболка с логотипом Nike. Удобная посадка.',
                'price': Decimal('2990.00'),
                'count': 500,
                'manufacturer': 'Nike',
                'is_limited': False,
                'specifications': [
                    {'name': 'Материал', 'value': '100% хлопок'},
                    {'name': 'Цвет', 'value': 'Черный'},
                    {'name': 'Размеры', 'value': 'S, M, L, XL'},
                ],
                'sort_index': 2,
            },
            {
                'name': 'Футболка Adidas Originals',
                'slug': 'adidas-tshirt-white',
                'category_slug': 'tshirts',
                'description': 'Белая футболка Adidas с трилистником',
                'full_description': 'Классическая футболка Adidas Originals с культовым логотипом.',
                'price': Decimal('3490.00'),
                'count': 300,
                'manufacturer': 'Adidas',
                'is_limited': False,
                'specifications': [
                    {'name': 'Материал', 'value': '100% хлопок'},
                    {'name': 'Цвет', 'value': 'Белый'},
                    {'name': 'Размеры', 'value': 'S, M, L, XL, XXL'},
                ],
                'sort_index': 1,
            },
            # Vacuum cleaners
            {
                'name': 'Dyson V15 Detect',
                'slug': 'dyson-v15-detect',
                'category_slug': 'vacuums',
                'description': 'Беспроводной пылесос с лазерным детектором пыли',
                'full_description': 'Dyson V15 Detect с мощным двигателем и лазером для обнаружения микроскопической пыли.',
                'price': Decimal('54990.00'),
                'count': 40,
                'manufacturer': 'Dyson',
                'is_limited': True,
                'specifications': [
                    {'name': 'Мощность всасывания', 'value': '230 AW'},
                    {'name': 'Время работы', 'value': 'до 60 минут'},
                    {'name': 'Объем пылесборника', 'value': '0.76 л'},
                    {'name': 'Вес', 'value': '3.1 kg'},
                ],
                'sort_index': 15,
            },
        ]

        created_products = []

        for prod_data in products_data:
            category = Category.objects.get(slug=prod_data['category_slug'])

            product, created = Product.objects.get_or_create(
                slug=prod_data['slug'],
                defaults={
                    'name': prod_data['name'],
                    'category': category,
                    'description': prod_data['description'],
                    'full_description': prod_data['full_description'],
                    'price': prod_data['price'],
                    'count': prod_data['count'],
                    'manufacturer': prod_data['manufacturer'],
                    'is_limited': prod_data['is_limited'],
                    'is_active': True,
                    'sort_index': prod_data['sort_index'],
                }
            )

            if created:
                self.stdout.write(f'  Created product: {product.name} - {product.price} руб.')

                # Add specifications
                for spec_data in prod_data.get('specifications', []):
                    Specification.objects.create(
                        product=product,
                        name=spec_data['name'],
                        value=spec_data['value']
                    )

                created_products.append(product)

        return created_products

    def create_reviews(self, products):
        """Create test reviews"""
        self.stdout.write('\nCreating reviews...')

        review_texts = [
            'Отличный товар! Очень доволен покупкой.',
            'Соответствует описанию. Рекомендую!',
            'Хорошее качество, быстрая доставка.',
            'Превзошел все ожидания!',
            'Лучшая покупка в этом году.',
            'Качество на высоте, цена адекватная.',
            'Пользуюсь уже месяц - без нареканий.',
            'Очень доволен. Всем советую!',
            'За эту цену - просто великолепно.',
            'Отличное соотношение цена/качество.',
        ]

        users = list(User.objects.filter(is_superuser=False))

        for product in products:
            # Create 2-5 reviews per product
            num_reviews = random.randint(2, 5)

            for _ in range(num_reviews):
                user = random.choice(users)
                rating = random.choices([3, 4, 5], weights=[1, 3, 6])[0]  # Больше хороших отзывов
                text = random.choice(review_texts)

                Review.objects.get_or_create(
                    product=product,
                    user=user,
                    defaults={
                        'rating': rating,
                        'text': text,
                    }
                )

        reviews_count = Review.objects.count()
        self.stdout.write(f'  Created {reviews_count} reviews')

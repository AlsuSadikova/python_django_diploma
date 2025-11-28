"""Simple management command to load minimal test data"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from shop.models import Category, Product, Review, Tag, ProductTag, Sale, Banner
from users.models import Profile
from decimal import Decimal
import random
from datetime import date, timedelta

User = get_user_model()

class Command(BaseCommand):
    help = 'Load simple test data'

    def handle(self, *args, **options):
        self.stdout.write('Creating test users...')
        users = []
        for i in range(1, 6):
            email = f'user{i}@example.com'
            if not User.objects.filter(email=email).exists():
                user = User.objects.create_user(
                    username=f'buyer{i}',
                    email=email,
                    password='123456',
                    first_name=f'User{i}',
                    last_name='Test'
                )
                if not hasattr(user, 'profile'):
                    Profile.objects.create(user=user, phone=f'+790000000{i}')
                users.append(user)
                self.stdout.write(f'  Created {email}')

        self.stdout.write('\nCreating categories...')
        cat_electronics, _ = Category.objects.get_or_create(
            slug='electronics',
            defaults={'name': 'Электроника', 'is_active': True}
        )
        cat_smartphones, _ = Category.objects.get_or_create(
            slug='smartphones',
            defaults={'name': 'Смартфоны', 'parent': cat_electronics, 'is_active': True}
        )
        cat_laptops, _ = Category.objects.get_or_create(
            slug='laptops',
            defaults={'name': 'Ноутбуки', 'parent': cat_electronics, 'is_active': True}
        )
        self.stdout.write('  Created categories')

        self.stdout.write('\nCreating products...')
        products_data = [
            {'name': 'iPhone 15 Pro', 'slug': 'iphone-15-pro', 'category': cat_smartphones, 'price': '89990.00', 'count': 50, 'manufacturer': 'Apple', 'sort_index': 10},
            {'name': 'Samsung S24 Ultra', 'slug': 'samsung-s24-ultra', 'category': cat_smartphones, 'price': '94990.00', 'count': 30, 'manufacturer': 'Samsung', 'sort_index': 9, 'is_limited': True},
            {'name': 'MacBook Pro 16"', 'slug': 'macbook-pro-16', 'category': cat_laptops, 'price': '299990.00', 'count': 15, 'manufacturer': 'Apple', 'sort_index': 8, 'is_limited': True},
            {'name': 'ASUS ROG Laptop', 'slug': 'asus-rog', 'category': cat_laptops, 'price': '149990.00', 'count': 25, 'manufacturer': 'ASUS', 'sort_index': 7},
        ]

        created_products = []
        for pdata in products_data:
            product, created = Product.objects.get_or_create(
                slug=pdata['slug'],
                defaults={
                    'name': pdata['name'],
                    'category': pdata['category'],
                    'description': f'Отличный {pdata["name"]}. Высокое качество.',
                    'short_description': f'{pdata["name"]} - лучший выбор',
                    'price': Decimal(pdata['price']),
                    'count': pdata['count'],
                    'manufacturer': pdata['manufacturer'],
                    'is_limited': pdata.get('is_limited', False),
                    'is_active': True,
                    'sort_index': pdata['sort_index'],
                }
            )
            if created:
                created_products.append(product)
                self.stdout.write(f'  Created {product.name}')

        self.stdout.write('\nCreating reviews...')
        reviews_count = 0
        if users and created_products:
            for product in created_products:
                for _ in range(random.randint(2, 4)):
                    user = random.choice(users) if users else User.objects.filter(is_superuser=False).first()
                    if user:
                        Review.objects.get_or_create(
                            product=product,
                            user=user,
                            defaults={
                                'rating': random.choice([4, 5]),
                                'text': 'Отличный товар! Рекомендую.'
                            }
                        )
                        reviews_count += 1

        # Create tags
        self.stdout.write('\nCreating tags...')
        tags_data = ['Новинка', 'Хит продаж', 'Скидка', 'Лимитированная серия']
        created_tags = []
        for tag_name in tags_data:
            tag, created = Tag.objects.get_or_create(name=tag_name)
            if created:
                created_tags.append(tag)
                self.stdout.write(f'  Created tag: {tag_name}')

        # Assign tags to products
        if created_tags and created_products:
            for product in created_products:
                # Assign 1-2 random tags
                product_tags = random.sample(created_tags, k=random.randint(1, 2))
                for tag in product_tags:
                    ProductTag.objects.get_or_create(product=product, tag=tag)

        # Create sales
        self.stdout.write('\nCreating sales...')
        sales_count = 0
        if created_products:
            # Create sales for first 2 products
            for product in created_products[:2]:
                today = date.today()
                sale, created = Sale.objects.get_or_create(
                    product=product,
                    defaults={
                        'title': f'Распродажа {product.name}',
                        'sale_price': product.price * Decimal('0.8'),  # 20% discount
                        'date_from': today,
                        'date_to': today + timedelta(days=30),
                        'is_active': True
                    }
                )
                if created:
                    sales_count += 1
                    self.stdout.write(f'  Created sale: {sale.title}')

        # Create banners
        self.stdout.write('\nCreating banners...')
        banners_count = 0
        if created_products:
            for i, product in enumerate(created_products[:3]):
                banner, created = Banner.objects.get_or_create(
                    product=product,
                    defaults={
                        'title': f'Специальное предложение: {product.name}',
                        'description': f'Купите {product.name} по выгодной цене!',
                        'is_active': True,
                        'sort_index': 10 - i
                    }
                )
                if created:
                    banners_count += 1
                    self.stdout.write(f'  Created banner: {banner.title}')

        self.stdout.write(self.style.SUCCESS(f'\n\nSUCCESS! Created:'))
        self.stdout.write(self.style.SUCCESS(f'  - {len(users)} users'))
        self.stdout.write(self.style.SUCCESS(f'  - {Category.objects.count()} categories'))
        self.stdout.write(self.style.SUCCESS(f'  - {len(created_products)} products'))
        self.stdout.write(self.style.SUCCESS(f'  - {reviews_count} reviews'))
        self.stdout.write(self.style.SUCCESS(f'  - {len(created_tags)} tags'))
        self.stdout.write(self.style.SUCCESS(f'  - {sales_count} sales'))
        self.stdout.write(self.style.SUCCESS(f'  - {banners_count} banners'))
        self.stdout.write(self.style.SUCCESS(f'\nTest credentials: user1@example.com / 123456'))

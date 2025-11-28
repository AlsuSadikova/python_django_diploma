"""
Models for the shop application.
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator


class SoftDeleteModel(models.Model):
    """Abstract model for soft deletion"""
    is_deleted = models.BooleanField('Удалено', default=False, db_index=True)
    deleted_at = models.DateTimeField('Дата удаления', null=True, blank=True)

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        """Soft delete - mark as deleted instead of removing from database"""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def hard_delete(self):
        """Permanently delete from database"""
        super().delete()


class Category(SoftDeleteModel):
    """Product category with hierarchy support"""
    name = models.CharField('Название', max_length=200)
    slug = models.SlugField('URL', unique=True, max_length=200)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name='Родительская категория'
    )
    icon = models.ImageField('Иконка', upload_to='categories/', null=True, blank=True)
    is_active = models.BooleanField('Активна', default=True, db_index=True)
    sort_index = models.IntegerField('Индекс сортировки', default=0, db_index=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['-sort_index', 'name']

    def __str__(self):
        return self.name


class Product(SoftDeleteModel):
    """Product model"""
    name = models.CharField('Название', max_length=500, db_index=True)
    slug = models.SlugField('URL', unique=True, max_length=500)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Категория'
    )
    description = models.TextField('Описание', blank=True)
    short_description = models.CharField('Краткое описание', max_length=500, blank=True)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    count = models.IntegerField('Количество на складе', default=0)
    manufacturer = models.CharField('Производитель', max_length=200, blank=True, db_index=True)
    is_limited = models.BooleanField('Ограниченный тираж', default=False, db_index=True)
    is_active = models.BooleanField('Активен', default=True, db_index=True)
    sort_index = models.IntegerField('Индекс сортировки', default=0, db_index=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-sort_index', '-created_at']
        indexes = [
            models.Index(fields=['category', '-created_at']),
            models.Index(fields=['-sort_index', '-created_at']),
        ]

    def __str__(self):
        return self.name

    @property
    def reviews_count(self):
        """Get count of reviews for this product"""
        return self.reviews.filter(is_approved=True).count()

    @property
    def main_image(self):
        """Get main product image"""
        image = self.images.filter(is_main=True).first()
        if not image:
            image = self.images.first()
        return image.image.url if image else None


class ProductImage(models.Model):
    """Product image"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='Товар'
    )
    image = models.ImageField('Изображение', upload_to='products/')
    is_main = models.BooleanField('Основное', default=False)
    sort_index = models.IntegerField('Порядок', default=0)

    class Meta:
        verbose_name = 'Изображение товара'
        verbose_name_plural = 'Изображения товаров'
        ordering = ['-is_main', 'sort_index']

    def __str__(self):
        return f'Изображение {self.product.name}'


class Specification(models.Model):
    """Product specification/characteristic"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='specifications',
        verbose_name='Товар'
    )
    name = models.CharField('Название', max_length=200)
    value = models.CharField('Значение', max_length=500)

    class Meta:
        verbose_name = 'Характеристика'
        verbose_name_plural = 'Характеристики'

    def __str__(self):
        return f'{self.name}: {self.value}'


class Review(models.Model):
    """Product review"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Товар'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Пользователь'
    )
    rating = models.IntegerField(
        'Рейтинг',
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField('Текст отзыва')
    is_approved = models.BooleanField('Одобрен', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
        unique_together = ['product', 'user']

    def __str__(self):
        return f'Отзыв от {self.user.username} на {self.product.name}'


class Cart(models.Model):
    """Shopping cart"""
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='cart',
        verbose_name='Пользователь',
        null=True,
        blank=True
    )
    session_key = models.CharField('Ключ сессии', max_length=40, null=True, blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Корзина'
        verbose_name_plural = 'Корзины'

    def __str__(self):
        if self.user:
            return f'Корзина {self.user.username}'
        return f'Корзина (сессия {self.session_key})'

    @property
    def total_price(self):
        """Calculate total cart price"""
        return sum(item.total_price for item in self.items.all())

    @property
    def total_count(self):
        """Calculate total items count"""
        return sum(item.count for item in self.items.all())


class CartItem(models.Model):
    """Shopping cart item"""
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Корзина'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        verbose_name='Товар'
    )
    count = models.IntegerField('Количество', default=1)
    added_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Элемент корзины'
        verbose_name_plural = 'Элементы корзины'
        unique_together = ['cart', 'product']

    def __str__(self):
        return f'{self.product.name} x {self.count}'

    @property
    def total_price(self):
        """Calculate total price for this item"""
        return self.product.price * self.count


class Order(SoftDeleteModel):
    """Customer order"""
    DELIVERY_TYPES = [
        ('regular', 'Обычная доставка'),
        ('express', 'Экспресс доставка'),
    ]

    PAYMENT_TYPES = [
        ('card', 'Онлайн картой'),
        ('someone', 'Онлайн со случайного чужого счёта'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Ожидает оплаты'),
        ('paid', 'Оплачен'),
        ('processing', 'В обработке'),
        ('shipped', 'Отправлен'),
        ('delivered', 'Доставлен'),
        ('cancelled', 'Отменён'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Пользователь'
    )
    full_name = models.CharField('ФИО', max_length=200)
    email = models.EmailField('Email')
    phone = models.CharField('Телефон', max_length=20)

    delivery_type = models.CharField('Тип доставки', max_length=20, choices=DELIVERY_TYPES)
    city = models.CharField('Город', max_length=200)
    address = models.TextField('Адрес')

    payment_type = models.CharField('Способ оплаты', max_length=20, choices=PAYMENT_TYPES)

    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='pending')
    comment = models.TextField('Комментарий', blank=True)

    products_cost = models.DecimalField('Стоимость товаров', max_digits=10, decimal_places=2)
    delivery_cost = models.DecimalField('Стоимость доставки', max_digits=10, decimal_places=2)
    total_cost = models.DecimalField('Общая стоимость', max_digits=10, decimal_places=2)

    is_paid = models.BooleanField('Оплачен', default=False)
    paid_at = models.DateTimeField('Дата оплаты', null=True, blank=True)

    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.id} от {self.user.username}'


class OrderItem(models.Model):
    """Order item"""
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        verbose_name='Товар'
    )
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    count = models.IntegerField('Количество', default=1)

    class Meta:
        verbose_name = 'Элемент заказа'
        verbose_name_plural = 'Элементы заказа'

    def __str__(self):
        return f'{self.product.name} x {self.count}'

    @property
    def total_price(self):
        """Calculate total price for this item"""
        return self.price * self.count


class Payment(models.Model):
    """Payment information"""
    STATUS_CHOICES = [
        ('pending', 'Ожидает оплаты'),
        ('processing', 'В обработке'),
        ('success', 'Успешно'),
        ('failed', 'Ошибка'),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Заказ'
    )
    card_number = models.CharField('Номер карты/счёта', max_length=8)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField('Сообщение об ошибке', blank=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Оплата'
        verbose_name_plural = 'Оплаты'
        ordering = ['-created_at']

    def __str__(self):
        return f'Оплата для заказа #{self.order.id}'


class Tag(models.Model):
    """Product tag"""
    name = models.CharField('Название', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ['name']

    def __str__(self):
        return self.name


class ProductTag(models.Model):
    """Many-to-Many relationship between Product and Tag"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='product_tags',
        verbose_name='Товар'
    )
    tag = models.ForeignKey(
        Tag,
        on_delete=models.CASCADE,
        related_name='product_tags',
        verbose_name='Тег'
    )

    class Meta:
        verbose_name = 'Тег товара'
        verbose_name_plural = 'Теги товаров'
        unique_together = ['product', 'tag']

    def __str__(self):
        return f'{self.product.name} - {self.tag.name}'


class Sale(SoftDeleteModel):
    """Product sale/discount"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='sales',
        verbose_name='Товар'
    )
    sale_price = models.DecimalField('Цена со скидкой', max_digits=10, decimal_places=2)
    date_from = models.DateField('Дата начала')
    date_to = models.DateField('Дата окончания')
    title = models.CharField('Название акции', max_length=200)
    is_active = models.BooleanField('Активна', default=True, db_index=True)

    class Meta:
        verbose_name = 'Распродажа'
        verbose_name_plural = 'Распродажи'
        ordering = ['-date_from']

    def __str__(self):
        return f'{self.title} - {self.product.name}'

    @property
    def is_valid(self):
        """Check if sale is currently active"""
        from django.utils import timezone
        today = timezone.now().date()
        return self.is_active and self.date_from <= today <= self.date_to


class Banner(models.Model):
    """Homepage banner"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='banners',
        verbose_name='Товар'
    )
    title = models.CharField('Заголовок', max_length=200, blank=True)
    description = models.TextField('Описание', blank=True)
    is_active = models.BooleanField('Активен', default=True, db_index=True)
    sort_index = models.IntegerField('Порядок отображения', default=0, db_index=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Баннер'
        verbose_name_plural = 'Баннеры'
        ordering = ['-sort_index', '-created_at']

    def __str__(self):
        return f'Баннер: {self.title or self.product.name}'

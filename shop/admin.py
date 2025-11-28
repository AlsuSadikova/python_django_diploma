"""
Django admin configuration for shop app.
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Product, ProductImage, Specification,
    Review, Cart, CartItem, Order, OrderItem, Payment,
    Tag, ProductTag, Sale, Banner
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'sort_index', 'created_at']
    list_filter = ['is_active', 'parent', 'created_at']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'sort_index']
    list_per_page = 50
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'slug', 'parent', 'icon')
        }),
        ('Настройки', {
            'fields': ('is_active', 'sort_index')
        }),
    )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'is_main', 'sort_index']


class SpecificationInline(admin.TabularInline):
    model = Specification
    extra = 1
    fields = ['name', 'value']


class ProductTagInline(admin.TabularInline):
    model = ProductTag
    extra = 1
    fields = ['tag']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'price', 'count', 'manufacturer',
        'is_limited', 'is_active', 'sort_index', 'created_at'
    ]
    list_filter = ['is_active', 'is_limited', 'category', 'manufacturer', 'created_at']
    search_fields = ['name', 'description', 'manufacturer']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['price', 'count', 'is_active', 'sort_index']
    inlines = [ProductImageInline, SpecificationInline, ProductTagInline]
    list_per_page = 50
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'slug', 'category', 'manufacturer')
        }),
        ('Описание', {
            'fields': ('short_description', 'description')
        }),
        ('Цена и наличие', {
            'fields': ('price', 'count')
        }),
        ('Настройки', {
            'fields': ('is_active', 'is_limited', 'sort_index')
        }),
    )

    actions = ['make_active', 'make_inactive', 'make_limited']

    def make_active(self, request, queryset):
        queryset.update(is_active=True)
    make_active.short_description = "Активировать выбранные товары"

    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)
    make_inactive.short_description = "Деактивировать выбранные товары"

    def make_limited(self, request, queryset):
        queryset.update(is_limited=True)
    make_limited.short_description = "Отметить как ограниченный тираж"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'rating', 'created_at']
    search_fields = ['product__name', 'user__username', 'text']
    list_editable = ['is_approved']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at']

    fieldsets = (
        ('Информация', {
            'fields': ('product', 'user', 'rating')
        }),
        ('Отзыв', {
            'fields': ('text', 'is_approved')
        }),
        ('Даты', {
            'fields': ('created_at',)
        }),
    )

    actions = ['approve_reviews', 'reject_reviews']

    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
    approve_reviews.short_description = "Одобрить выбранные отзывы"

    def reject_reviews(self, request, queryset):
        queryset.update(is_approved=False)
    reject_reviews.short_description = "Отклонить выбранные отзывы"


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    fields = ['product', 'count', 'added_at']
    readonly_fields = ['added_at']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'session_key', 'total_items', 'total_price_display', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'session_key']
    inlines = [CartItemInline]
    readonly_fields = ['created_at', 'updated_at']

    def total_items(self, obj):
        return obj.total_count
    total_items.short_description = 'Количество товаров'

    def total_price_display(self, obj):
        return f'{obj.total_price} ₽'
    total_price_display.short_description = 'Общая стоимость'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ['product', 'price', 'count', 'total_price']
    readonly_fields = ['total_price']


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    fields = ['status', 'card_number', 'error_message', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'full_name', 'status', 'delivery_type',
        'is_paid', 'total_cost', 'created_at'
    ]
    list_filter = ['status', 'is_paid', 'delivery_type', 'payment_type', 'created_at']
    search_fields = ['user__username', 'full_name', 'email', 'phone']
    list_editable = ['status']
    inlines = [OrderItemInline, PaymentInline]
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at', 'paid_at']

    fieldsets = (
        ('Пользователь', {
            'fields': ('user', 'full_name', 'email', 'phone')
        }),
        ('Доставка', {
            'fields': ('delivery_type', 'city', 'address')
        }),
        ('Оплата', {
            'fields': ('payment_type', 'is_paid', 'paid_at')
        }),
        ('Стоимость', {
            'fields': ('products_cost', 'delivery_cost', 'total_cost')
        }),
        ('Статус', {
            'fields': ('status', 'comment')
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    actions = ['mark_as_paid', 'mark_as_shipped']

    def mark_as_paid(self, request, queryset):
        from django.utils import timezone
        queryset.update(is_paid=True, status='paid', paid_at=timezone.now())
    mark_as_paid.short_description = "Отметить как оплаченный"

    def mark_as_shipped(self, request, queryset):
        queryset.update(status='shipped')
    mark_as_shipped.short_description = "Отметить как отправленный"


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'status', 'card_number', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['order__id', 'card_number']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Информация', {
            'fields': ('order', 'card_number', 'status')
        }),
        ('Ошибка', {
            'fields': ('error_message',)
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']
    search_fields = ['name']
    ordering = ['name']


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['title', 'product', 'sale_price', 'date_from', 'date_to', 'is_active', 'is_valid']
    list_filter = ['is_active', 'date_from', 'date_to']
    search_fields = ['title', 'product__name']
    list_editable = ['is_active']
    date_hierarchy = 'date_from'

    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'product', 'sale_price')
        }),
        ('Период действия', {
            'fields': ('date_from', 'date_to', 'is_active')
        }),
    )

    def is_valid(self, obj):
        return obj.is_valid
    is_valid.boolean = True
    is_valid.short_description = 'Активна сейчас'


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'product', 'is_active', 'sort_index', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['title', 'product__name']
    list_editable = ['is_active', 'sort_index']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'description', 'product')
        }),
        ('Настройки', {
            'fields': ('is_active', 'sort_index')
        }),
    )

"""
Serializers for shop API.
"""
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    Category, Product, ProductImage, Specification,
    Review, Cart, CartItem, Order, OrderItem, Payment,
    Tag, Sale, Banner
)


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category"""
    image = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'image']

    def get_title(self, obj):
        return obj.name

    def get_image(self, obj):
        if obj.icon:
            request = self.context.get('request')
            return {
                'src': request.build_absolute_uri(obj.icon.url) if request else obj.icon.url,
                'alt': obj.name
            }
        return {'src': None, 'alt': obj.name}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['title'] = instance.name
        return data


class ProductImageSerializer(serializers.ModelSerializer):
    """Serializer for ProductImage"""
    src = serializers.SerializerMethodField()
    alt = serializers.SerializerMethodField()

    class Meta:
        model = ProductImage
        fields = ['src', 'alt']

    def get_src(self, obj):
        if obj.image:
            request = self.context.get('request')
            return request.build_absolute_uri(obj.image.url) if request else obj.image.url
        return None

    def get_alt(self, obj):
        return obj.product.name


class SpecificationSerializer(serializers.ModelSerializer):
    """Serializer for Specification"""
    class Meta:
        model = Specification
        fields = ['name', 'value']


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for Review"""
    author = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    date = serializers.DateTimeField(source='created_at', format='%Y-%m-%d %H:%M', read_only=True)

    class Meta:
        model = Review
        fields = ['author', 'email', 'text', 'rating', 'date']
        read_only_fields = ['author', 'email', 'date']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        validated_data['product_id'] = self.context['product_id']
        return super().create(validated_data)


class ProductListSerializer(serializers.ModelSerializer):
    """Serializer for Product list"""
    images = ProductImageSerializer(many=True, read_only=True)
    tags = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ['id', 'category', 'price', 'count', 'name',
                  'description', 'images', 'tags', 'reviews']

    def get_title(self, obj):
        return obj.name

    def get_description(self, obj):
        return obj.short_description

    def get_freeDelivery(self, obj):
        from django.conf import settings
        return obj.price >= settings.FREE_DELIVERY_FROM

    def get_tags(self, obj):
        tags = []
        if obj.is_limited:
            tags.append({'id': 1, 'name': 'Limited Edition'})
        return tags

    def get_reviews(self, obj):
        return obj.reviews_count

    def get_rating(self, obj):
        reviews = obj.reviews.filter(is_approved=True)
        if reviews.exists():
            return reviews.aggregate(models.Avg('rating'))['rating__avg']
        return 0

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['title'] = instance.name
        data['description'] = instance.short_description
        data['date'] = instance.created_at.strftime('%Y-%m-%d %H:%M')
        data['freeDelivery'] = self.get_freeDelivery(instance)
        data['rating'] = self.get_rating(instance)
        return data


class ProductDetailSerializer(serializers.ModelSerializer):
    """Serializer for Product detail"""
    images = ProductImageSerializer(many=True, read_only=True)
    tags = serializers.SerializerMethodField()
    reviews = ReviewSerializer(many=True, read_only=True)
    specifications = SpecificationSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'category', 'price', 'count', 'name',
                  'description', 'short_description', 'images',
                  'tags', 'reviews', 'specifications']

    def get_tags(self, obj):
        tags = []
        if obj.is_limited:
            tags.append({'id': 1, 'name': 'Limited Edition'})
        return tags

    def get_rating(self, obj):
        from django.db import models as django_models
        reviews = obj.reviews.filter(is_approved=True)
        if reviews.exists():
            return reviews.aggregate(django_models.Avg('rating'))['rating__avg']
        return 0

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['title'] = instance.name
        data['description'] = instance.short_description
        data['fullDescription'] = instance.description
        data['date'] = instance.created_at.strftime('%Y-%m-%d %H:%M')
        from django.conf import settings
        data['freeDelivery'] = instance.price >= settings.FREE_DELIVERY_FROM
        data['rating'] = self.get_rating(instance)
        return data


class CartItemSerializer(serializers.ModelSerializer):
    """Serializer for CartItem"""
    product = ProductListSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_id', 'count']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['price'] = float(instance.product.price)
        return data


class CartSerializer(serializers.ModelSerializer):
    """Serializer for Cart"""
    items = CartItemSerializer(many=True, read_only=True)

    class Meta:
        model = Cart
        fields = ['id', 'items', 'total_price', 'total_count']
        read_only_fields = ['total_price', 'total_count']


class OrderItemSerializer(serializers.ModelSerializer):
    """Serializer for OrderItem"""
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'price', 'count']


class OrderSerializer(serializers.ModelSerializer):
    """Serializer for Order"""
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'created_at', 'full_name', 'email', 'phone',
            'delivery_type', 'payment_type', 'total_cost', 'status',
            'city', 'address', 'products_cost', 'delivery_cost',
            'is_paid', 'items'
        ]
        read_only_fields = ['created_at', 'is_paid', 'products_cost', 'delivery_cost', 'total_cost']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['createdAt'] = instance.created_at.strftime('%Y-%m-%d %H:%M')
        data['fullName'] = instance.full_name
        data['deliveryType'] = instance.delivery_type
        data['paymentType'] = instance.payment_type
        data['totalCost'] = float(instance.total_cost)
        data['productsCost'] = float(instance.products_cost)
        data['deliveryCost'] = float(instance.delivery_cost)
        return data


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment"""
    number = serializers.CharField(source='card_number', max_length=8)

    class Meta:
        model = Payment
        fields = ['number', 'status', 'error_message']
        read_only_fields = ['status', 'error_message']

    def validate_number(self, value):
        """Validate card number"""
        # Check if number is digit
        if not value.isdigit():
            raise serializers.ValidationError('Номер должен содержать только цифры')

        # Check length
        if len(value) > 8:
            raise serializers.ValidationError('Номер не должен быть длиннее 8 цифр')

        # Check if even
        if int(value) % 2 != 0:
            raise serializers.ValidationError('Номер должен быть чётным')

        return value


class TagSerializer(serializers.ModelSerializer):
    """Serializer for Tag"""
    class Meta:
        model = Tag
        fields = ['id', 'name']


class SaleSerializer(serializers.ModelSerializer):
    """Serializer for Sale"""
    price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    salePrice = serializers.DecimalField(source='sale_price', max_digits=10, decimal_places=2)
    dateFrom = serializers.DateField(source='date_from', format='%m-%d')
    dateTo = serializers.DateField(source='date_to', format='%m-%d')
    images = serializers.SerializerMethodField()

    class Meta:
        model = Sale
        fields = ['id', 'price', 'salePrice', 'dateFrom', 'dateTo', 'title', 'images']

    def get_images(self, obj):
        """Get product images"""
        product_images = obj.product.images.all()[:1]
        if product_images:
            request = self.context.get('request')
            return [{
                'src': request.build_absolute_uri(img.image.url) if request else img.image.url,
                'alt': obj.product.name
            } for img in product_images]
        return []

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['href'] = f'/product/{instance.product.id}/'
        return data


class BannerSerializer(serializers.ModelSerializer):
    """Serializer for Banner (uses ProductListSerializer)"""

    def to_representation(self, instance):
        """Return product data for banner"""
        from .serializers import ProductListSerializer
        return ProductListSerializer(instance.product, context=self.context).data

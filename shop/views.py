"""
API views for shop app.
"""
from rest_framework import generics, views, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.db.models import Q, Count, Avg
from django.conf import settings
from .models import Category, Product, Review, Cart, CartItem, Order, OrderItem, Payment, Tag, Sale, Banner
from .serializers import (
    CategorySerializer, ProductListSerializer, ProductDetailSerializer,
    ReviewSerializer, CartSerializer, CartItemSerializer,
    OrderSerializer, PaymentSerializer, TagSerializer, SaleSerializer, BannerSerializer
)
from .tasks import process_payment


class CategoryListView(views.APIView):
    """List all active categories"""

    def get(self, request):
        categories = Category.objects.filter(
            is_active=True,
            is_deleted=False,
            parent=None
        )[:3]  # Top 3 categories for main page

        serializer = CategorySerializer(categories, many=True, context={'request': request})
        return Response(serializer.data)


class ProductListView(generics.ListAPIView):
    """List products with filtering and sorting"""
    serializer_class = ProductListSerializer

    def get_queryset(self):
        queryset = Product.objects.filter(
            is_active=True,
            is_deleted=False
        ).select_related('category').prefetch_related('images', 'reviews')

        # Filter by name
        name = self.request.query_params.get('filter[name]')
        if name:
            queryset = queryset.filter(name__icontains=name)

        # Filter by price
        min_price = self.request.query_params.get('filter[minPrice]')
        max_price = self.request.query_params.get('filter[maxPrice]')
        if min_price:
            queryset = queryset.filter(price__gte=min_price)
        if max_price:
            queryset = queryset.filter(price__lte=max_price)

        # Filter by category
        category = self.request.query_params.get('filter[category]')
        if category:
            queryset = queryset.filter(category_id=category)

        # Filter by manufacturer
        manufacturer = self.request.query_params.get('filter[manufacturer]')
        if manufacturer:
            queryset = queryset.filter(manufacturer__icontains=manufacturer)

        # Sorting
        sort_param = self.request.query_params.get('sort', 'popular')
        if sort_param == 'price':
            queryset = queryset.order_by('price')
        elif sort_param == '-price':
            queryset = queryset.order_by('-price')
        elif sort_param == 'reviews':
            queryset = queryset.annotate(reviews_count=Count('reviews')).order_by('-reviews_count')
        elif sort_param == 'date':
            queryset = queryset.order_by('-created_at')
        else:  # popular
            queryset = queryset.order_by('-sort_index', '-created_at')

        return queryset


class ProductDetailView(generics.RetrieveAPIView):
    """Get product detail"""
    queryset = Product.objects.filter(is_active=True, is_deleted=False)
    serializer_class = ProductDetailSerializer

    def get_queryset(self):
        return super().get_queryset().select_related('category').prefetch_related(
            'images', 'reviews', 'specifications'
        )


class ProductPopularView(generics.ListAPIView):
    """Get popular products (top products)"""
    serializer_class = ProductListSerializer

    def get_queryset(self):
        return Product.objects.filter(
            is_active=True,
            is_deleted=False
        ).select_related('category').prefetch_related('images').order_by('-sort_index', '-created_at')[:8]


class ProductLimitedView(generics.ListAPIView):
    """Get limited edition products"""
    serializer_class = ProductListSerializer

    def get_queryset(self):
        return Product.objects.filter(
            is_active=True,
            is_deleted=False,
            is_limited=True
        ).select_related('category').prefetch_related('images').order_by('-created_at')[:16]


class ReviewListCreateView(generics.ListCreateAPIView):
    """List and create reviews for a product"""
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        product_id = self.kwargs['product_id']
        return Review.objects.filter(
            product_id=product_id,
            is_approved=True
        ).select_related('user').order_by('-created_at')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['product_id'] = self.kwargs['product_id']
        return context


class CartView(views.APIView):
    """Get, update and clear cart"""

    def get_cart(self, request):
        """Get or create cart for user or session"""
        if request.user.is_authenticated:
            cart, _ = Cart.objects.get_or_create(user=request.user)
        else:
            session_key = request.session.session_key
            if not session_key:
                request.session.create()
                session_key = request.session.session_key
            cart, _ = Cart.objects.get_or_create(session_key=session_key)
        return cart

    def get(self, request):
        """Get cart contents"""
        cart = self.get_cart(request)
        serializer = CartSerializer(cart, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        """Add product to cart"""
        cart = self.get_cart(request)
        product_id = request.data.get('id')
        count = request.data.get('count', 1)

        try:
            product = Product.objects.get(id=product_id, is_active=True, is_deleted=False)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'count': count}
        )

        if not created:
            cart_item.count += count
            cart_item.save()

        serializer = CartItemSerializer(cart_item, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def delete(self, request):
        """Remove product from cart"""
        cart = self.get_cart(request)
        product_id = request.data.get('id')
        count = request.data.get('count', 1)

        try:
            cart_item = CartItem.objects.get(cart=cart, product_id=product_id)
        except CartItem.DoesNotExist:
            return Response({'error': 'Item not found'}, status=status.HTTP_404_NOT_FOUND)

        cart_item.count -= count
        if cart_item.count <= 0:
            cart_item.delete()
        else:
            cart_item.save()

        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderListCreateView(views.APIView):
    """List and create orders"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Get user's orders"""
        orders = Order.objects.filter(
            user=request.user,
            is_deleted=False
        ).prefetch_related('items__product').order_by('-created_at')

        serializer = OrderSerializer(orders, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        """Create order from cart"""
        cart = Cart.objects.filter(user=request.user).first()
        if not cart or not cart.items.exists():
            return Response({'error': 'Cart is empty'}, status=status.HTTP_400_BAD_REQUEST)

        # Calculate costs
        products_cost = cart.total_price
        delivery_cost = self.calculate_delivery_cost(
            products_cost,
            request.data.get('deliveryType', 'regular')
        )
        total_cost = products_cost + delivery_cost

        # Create order
        order = Order.objects.create(
            user=request.user,
            full_name=request.data.get('fullName', request.user.get_full_name()),
            email=request.data.get('email', request.user.email),
            phone=request.data.get('phone', ''),
            delivery_type=request.data.get('deliveryType', 'regular'),
            city=request.data.get('city', ''),
            address=request.data.get('address', ''),
            payment_type=request.data.get('paymentType', 'card'),
            comment=request.data.get('comment', ''),
            products_cost=products_cost,
            delivery_cost=delivery_cost,
            total_cost=total_cost,
        )

        # Create order items from cart
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                price=cart_item.product.price,
                count=cart_item.count
            )

        # Clear cart
        cart.items.all().delete()

        serializer = OrderSerializer(order, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def calculate_delivery_cost(self, products_cost, delivery_type):
        """Calculate delivery cost based on order total and delivery type"""
        if delivery_type == 'express':
            return settings.EXPRESS_DELIVERY_COST

        if products_cost >= settings.FREE_DELIVERY_FROM:
            return 0

        return settings.DELIVERY_COST


class OrderDetailView(generics.RetrieveAPIView):
    """Get order detail"""
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(
            user=self.request.user,
            is_deleted=False
        ).prefetch_related('items__product')


class PaymentView(views.APIView):
    """Process payment"""
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        """Process payment for order"""
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        if order.is_paid:
            return Response({'error': 'Order already paid'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = PaymentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        card_number = serializer.validated_data['card_number']

        # Start async payment processing
        process_payment.delay(order_id, card_number)

        return Response({
            'message': 'Ждём подтверждения оплаты от платёжной системы',
            'order_id': order_id
        })

    def get(self, request, order_id):
        """Get payment status"""
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

        payment = order.payments.order_by('-created_at').first()

        if not payment:
            return Response({'status': 'pending', 'message': 'No payment attempts yet'})

        return Response({
            'status': payment.status,
            'error_message': payment.error_message,
            'is_paid': order.is_paid
        })


class TagsView(views.APIView):
    """Get all tags"""

    def get(self, request):
        """List all tags"""
        tags = Tag.objects.all()
        serializer = TagSerializer(tags, many=True)
        return Response(serializer.data)


class SalesView(generics.ListAPIView):
    """Get sales/discounts"""
    serializer_class = SaleSerializer

    def get_queryset(self):
        """Get active sales"""
        from django.utils import timezone
        today = timezone.now().date()

        return Sale.objects.filter(
            is_active=True,
            is_deleted=False,
            date_from__lte=today,
            date_to__gte=today
        ).select_related('product').prefetch_related('product__images')


class BannersView(views.APIView):
    """Get homepage banners"""

    def get(self, request):
        """List active banners"""
        banners = Banner.objects.filter(
            is_active=True
        ).select_related('product').prefetch_related('product__images').order_by('-sort_index', '-created_at')[:5]

        serializer = BannerSerializer(banners, many=True, context={'request': request})
        return Response(serializer.data)

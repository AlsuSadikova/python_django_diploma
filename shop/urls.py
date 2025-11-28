"""
URL configuration for shop app API.
"""
from django.urls import path
from . import views

app_name = 'shop'

urlpatterns = [
    # Categories
    path('categories/', views.CategoryListView.as_view(), name='categories'),

    # Products
    path('catalog/', views.ProductListView.as_view(), name='catalog'),
    path('product/<int:pk>/', views.ProductDetailView.as_view(), name='product-detail'),
    path('products/popular/', views.ProductPopularView.as_view(), name='products-popular'),
    path('products/limited/', views.ProductLimitedView.as_view(), name='products-limited'),

    # Reviews
    path('product/<int:product_id>/review/', views.ReviewListCreateView.as_view(), name='review'),

    # Cart/Basket
    path('basket/', views.CartView.as_view(), name='basket'),

    # Orders
    path('orders/', views.OrderListCreateView.as_view(), name='orders'),
    path('orders/<int:pk>/', views.OrderDetailView.as_view(), name='order-detail'),

    # Payment
    path('payment/<int:order_id>/', views.PaymentView.as_view(), name='payment'),

    # Sales, Banners, Tags
    path('sales/', views.SalesView.as_view(), name='sales'),
    path('banners/', views.BannersView.as_view(), name='banners'),
    path('tags/', views.TagsView.as_view(), name='tags'),
]

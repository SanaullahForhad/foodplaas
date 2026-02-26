# products/urls.py
from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    # Product URLs
    path('', views.product_list, name='product_list'),
    path('search/', views.product_search, name='product_search'),
    path('featured/', views.featured_products, name='featured_products'),
    path('new-arrivals/', views.new_arrivals, name='new_arrivals'),
    path('quick-view/<slug:slug>/', views.quick_view, name='quick_view'),
    path('stats/<uuid:product_id>/', views.get_product_stats, name='product_stats'),
    path('ajax/list/', views.product_list_ajax, name='product_list_ajax'),

    # Category URLs
    path('categories/', views.category_list, name='category_list'),  # এই লাইনটি ঠিক আছে
    path('category/<slug:slug>/', views.category_detail, name='category_detail'),
    path('category/<slug:category_slug>/products/', views.category_products, name='category_products'),

    # Product Detail (সবশেষে রাখুন যাতে অন্যান্য URL এর সাথে কনফ্লিক্ট না হয়)
    path('<slug:slug>/', views.product_detail, name='product_detail'),

    # Review URLs
    path('reviews/my/', views.my_reviews, name='my_reviews'),
    path('review/<uuid:review_id>/edit/', views.edit_review, name='edit_review'),
    path('check-review/<uuid:product_id>/', views.check_review, name='check_review'),
    path('review/add/<uuid:product_id>/', views.add_review, name='add_review'),
    path('review/delete/<uuid:review_id>/', views.delete_review, name='delete_review'),

    # Vendor URLs
    path('vendor/products/', views.vendor_products, name='vendor_products'),
    path('vendor/products/add/', views.add_product, name='add_product'),
    path('vendor/products/<uuid:product_id>/edit/', views.edit_product, name='edit_product'),
    path('vendor/products/<uuid:product_id>/delete/', views.delete_product, name='delete_product'),
    path('vendor/products/<uuid:product_id>/duplicate/', views.duplicate_product, name='duplicate_product'),
    path('vendor/products/', views.vendor_products, name='vendor_products'),
    path('vendor/<uuid:vendor_id>/products/', views.vendor_public_products, name='vendor_public_products'),
    path('vendor/<uuid:vendor_id>/', views.vendor_products, name='vendor_products'),
    path('delete/<uuid:product_id>/', views.delete_product, name='delete_product'),

    # Wishlist URLs
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/toggle/<uuid:product_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('wishlist/check/<uuid:product_id>/', views.check_wishlist, name='check_wishlist'),
    path('wishlist/count/', views.wishlist_count, name='wishlist_count'),

    # Admin Category URLs
    path('admin/categories/', views.admin_category_list, name='admin_category_list'),
    path('admin/categories/add/', views.admin_category_add, name='admin_category_add'),
    path('admin/categories/<uuid:category_id>/edit/', views.admin_category_edit, name='admin_category_edit'),
    path('admin/categories/<uuid:category_id>/delete/', views.admin_category_delete, name='admin_category_delete'),
    path('admin/categories/bulk-action/', views.admin_category_bulk_action, name='admin_category_bulk_action'),
]

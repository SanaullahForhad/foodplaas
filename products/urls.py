# products/urls.py
from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    # ১. Static এবং Specific paths (সবার আগে থাকবে)
    path('', views.product_list, name='product_list'),
    path('search/', views.product_search, name='product_search'),
    path('category/<slug:category_slug>/', views.category_products, name='category_products'),
    path('my-reviews/', views.my_reviews, name='my_reviews'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('wishlist/count/', views.wishlist_count, name='wishlist_count'),
    
    # ২. ID বা Slug বেজড ডাইনামিক পাথ (মাঝখানে থাকবে)
    path('review/<slug:slug>/', views.product_review, name='product_review'),
    path('quick-view/<slug:slug>/', views.quick_view, name='quick_view'),
    path('wishlist/toggle/<int:product_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('wishlist/check/<int:product_id>/', views.check_wishlist, name='check_wishlist'),
    
    # ৩. সবচেয়ে সাধারণ পাথ (সবার শেষে থাকবে)
    # এটি শেষে রাখার কারণ হলো যাতে 'category' বা 'search' কে জ্যাঙ্গো ভুল করে প্রোডাক্ট স্লাগ মনে না করে
    path('<slug:slug>/', views.product_detail, name='product_detail'),
]


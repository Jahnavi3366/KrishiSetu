
from django.urls import path
from . import views

urlpatterns = [
    # Home
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("chatbot/", views.chatbot, name="chatbot"),

    # Authentication
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="user_login"),
    path("logout/", views.user_logout, name="user_logout"),

    # Dashboards
    path("farmer/dashboard/", views.farmer_dashboard, name="farmer_dashboard"),
    path("customer/dashboard/", views.customer_dashboard, name="customer_dashboard"),

    # Farmer products
    path("farmer/add-crop/", views.add_crop, name="add_crop"),
    path("farmer/my-products/", views.my_products, name="my_products"),

    # Marketplace
    path("marketplace/", views.marketplace, name="marketplace"),
    path("crop/<int:crop_id>/", views.crop_detail, name="crop_detail"),

    # Cart
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:crop_id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/remove/<int:item_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("cart/update/<int:item_id>/", views.update_cart_item, name="update_cart_item"),

    # Checkout and Buy Now
    path("checkout/", views.checkout, name="checkout"),
    path("buy-now/<int:crop_id>/", views.buy_now, name="buy_now"),

    # Orders
    path("order/success/<int:order_id>/", views.order_success, name="order_success"),
    path("my-orders/", views.my_orders, name="my_orders"),
    path("order/<int:order_id>/", views.order_detail, name="order_detail"),
    path("order/<int:order_id>/cancel/", views.cancel_order, name="cancel_order"),

    # Addresses
    path("addresses/", views.address_list, name="address_list"),
    path("addresses/add/", views.add_address, name="add_address"),
    path("addresses/<int:address_id>/edit/", views.edit_address, name="edit_address"),
    path("addresses/<int:address_id>/delete/", views.delete_address, name="delete_address"),
    path("addresses/<int:address_id>/default/", views.set_default_address, name="set_default_address"),

    # Buyer profile and verification
    path("buyer-profile/", views.buyer_profile, name="buyer_profile"),
    path("buyer-verification/", views.submit_buyer_verification, name="submit_buyer_verification"),

    # Admin
    path("admin/farmer-proof/<int:verification_id>/", views.admin_farmer_proof, name="admin_farmer_proof"),
]

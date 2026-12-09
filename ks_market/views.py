
import os
from decimal import Decimal, InvalidOperation
from datetime import timedelta
from types import SimpleNamespace

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse
from django.db import transaction
from django.db.models import F, Sum, Q,Count
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    RegistrationForm,
    AddressForm,
    BuyerProfileForm,
    BuyerVerificationForm,
)
from .crop_forms import CropForm
from .models import (
    UserProfile,
    FarmerVerification,
    Crop,
    CartItem,
    Order,
    OrderItem,
    BuyerProfile,
    BuyerVerification,
    BuyerCropLimit,
    SpecialEventApproval,
    Address,
)


# ==================================================
# COMMON HELPERS
# ==================================================

HALF_KG = Decimal("0.5")
ZERO_KG = Decimal("0.00")
LARGE_ORDER_QUANTITY_KG = Decimal("10.00")

ACTIVE_ORDER_STATUSES = [
    "placed",
    "processing",
    "shipped",
    "delivered",
]


def get_dashboard_url(user):
    profile = getattr(user, "profile", None)

    if profile is None:
        return "home"

    if profile.role == "farmer":
        return "farmer_dashboard"

    if profile.role == "customer":
        return "customer_dashboard"

    return "home"


def customer_only(request):
    profile = getattr(request.user, "profile", None)
    return profile is not None and profile.role == "customer"


def get_valid_quantity(value):
    """Accept positive quantities in increments of 0.5 kg."""

    try:
        quantity = Decimal(str(value))

        if not quantity.is_finite():
            return None

        if quantity < HALF_KG:
            return None

        if quantity % HALF_KG != ZERO_KG:
            return None

        return quantity

    except (InvalidOperation, TypeError, ValueError):
        return None


def get_previous_crop_quantity(user, category, crop_name, period_start):
    """Combine purchases of the same crop across all farmers."""

    category_display = dict(Crop.CATEGORY_CHOICES).get(
        category,
        category,
    )

    return OrderItem.objects.filter(
        order__customer=user,
        order__created_at__date__gte=period_start,
        order__created_at__date__lte=timezone.localdate(),
        order__status__in=ACTIVE_ORDER_STATUSES,
        crop_name__iexact=crop_name.strip(),
    ).filter(
        Q(crop__category=category)
        | Q(crop_category__iexact=category_display)
    ).aggregate(
        total=Sum("quantity")
    )["total"] or ZERO_KG


def get_crop_lookup_key(crop):
    return (
        crop.category,
        crop.crop_name.strip().lower(),
    )


def get_customer_addresses(user):
    return Address.objects.filter(
        customer=user
    ).order_by("-is_default", "-id")


def get_order_cancellation_window(order):
    total_quantity = order.items.aggregate(
        total=Sum("quantity")
    )["total"] or ZERO_KG

    if total_quantity > LARGE_ORDER_QUANTITY_KG:
        return timedelta(hours=1)

    return timedelta(minutes=30)


def get_crop_snapshot(crop):
    farmer_name = (
        crop.farmer.get_full_name()
        or crop.farmer.username
    )

    farmer_profile = getattr(
        crop.farmer,
        "profile",
        None,
    )

    farmer_location = (
        crop.location
        or (
            farmer_profile.location
            if farmer_profile
            else ""
        )
    )

    return {
        "farmer_name": farmer_name,
        "farmer_location": farmer_location,
        "crop_image": crop.image.url if crop.image else "",
    }


def create_order_from_prepared_items(user, address, prepared_items):
    """Create one order from already validated and locked crops."""

    total = sum(
        (subtotal for crop, quantity, subtotal in prepared_items),
        ZERO_KG,
    )

    order = Order.objects.create(
        customer=user,
        total_amount=total,
        payment_method="cod",
        payment_status="pending",
        status="placed",
        delivery_recipient_name=address.recipient_name,
        delivery_phone=address.phone,
        delivery_address=address.full_address,
        delivery_latitude=address.latitude,
        delivery_longitude=address.longitude,
    )

    for crop, quantity, subtotal in prepared_items:

        snapshot = get_crop_snapshot(crop)

        OrderItem.objects.create(
            order=order,
            crop=crop,
            farmer=crop.farmer,
            crop_name=crop.crop_name,
            crop_variety=crop.variety,
            crop_category=crop.get_category_display(),
            crop_description=crop.description,
            farming_method=crop.get_farming_method_display(),
            quality_grade=crop.get_quality_grade_display(),
            crop_image=snapshot["crop_image"],
            farmer_name=snapshot["farmer_name"],
            farmer_location=snapshot["farmer_location"],
            quantity=quantity,
            price_per_kg=crop.price_per_kg,
            subtotal=subtotal,
        )

        Crop.objects.filter(
            pk=crop.pk
        ).update(
            quantity=F("quantity") - quantity
        )

    return order


def get_locked_approved_crop(crop_id):
    """Retrieve and lock a crop only if its farmer is approved."""

    return Crop.objects.select_for_update().select_related(
        "farmer",
        "farmer__profile",
    ).filter(
        pk=crop_id,
        farmer__profile__role="farmer",
        farmer__profile__verification_status="approved",
    ).first()


# ==================================================
# HOME
# ==================================================

def home(request):
    return render(request, "ks_market/home.html")


def about(request):
    return render(request, "ks_market/about.html")


def chatbot(request):
    return render(request, "ks_market/chatbot.html")


# ==================================================
# REGISTRATION
# ==================================================

def register(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    if request.method == "POST":

        form = RegistrationForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            role = form.cleaned_data["role"]
            proof = form.cleaned_data.get("farmer_proof")

            with transaction.atomic():

                user = form.save()

                if role == "farmer":

                    UserProfile.objects.create(
                        user=user,
                        role="farmer",
                        phone=form.cleaned_data["phone"],
                        location=form.cleaned_data["location"],
                        latitude=form.cleaned_data.get("farm_latitude"),
                        longitude=form.cleaned_data.get("farm_longitude"),
                        verification_status="pending",
                    )

                    FarmerVerification.objects.create(
                        user=user,
                        proof_file=proof,
                    )

                else:

                    address = Address.objects.create(
                        customer=user,
                        label=form.cleaned_data.get("label") or "home",
                        recipient_name=form.cleaned_data["recipient_name"],
                        phone=form.cleaned_data["phone"],
                        address_line=form.cleaned_data["address_line"],
                        landmark=form.cleaned_data.get("landmark") or "",
                        city=form.cleaned_data["city"],
                        state=form.cleaned_data["state"],
                        pincode=form.cleaned_data["pincode"],
                        latitude=form.cleaned_data.get("address_latitude"),
                        longitude=form.cleaned_data.get("address_longitude"),
                        is_default=True,
                    )

                    UserProfile.objects.create(
                        user=user,
                        role="customer",
                        phone=form.cleaned_data["phone"],
                        location=address.full_address,
                        verification_status="pending",
                    )

                    BuyerProfile.objects.get_or_create(
                        user=user,
                        defaults={
                            "category": "household",
                            "family_members": 1,
                        },
                    )

            login(request, user)

            messages.success(
                request,
                "Registration successful! Your account is pending verification.",
            )

            return redirect(get_dashboard_url(user))

    else:
        form = RegistrationForm()

    return render(
        request,
        "ks_market/register.html",
        {"form": form},
    )


# ==================================================
# LOGIN / LOGOUT
# ==================================================

def user_login(request):

    if request.user.is_authenticated:
        return redirect(get_dashboard_url(request.user))

    if request.method == "POST":

        form = AuthenticationForm(
            request,
            data=request.POST,
        )

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            messages.success(request, "Login successful!")

            return redirect(get_dashboard_url(user))

        messages.error(request, "Invalid username or password.")

    else:
        form = AuthenticationForm()

    return render(
        request,
        "ks_market/login.html",
        {"form": form},
    )

@login_required
def user_logout(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("home")

@login_required
def farmer_dashboard(request):
    profile = getattr(request.user, "profile", None)

    if profile is None or profile.role != "farmer":
        return redirect(get_dashboard_url(request.user))

    crops = Crop.objects.filter(farmer=request.user).order_by("-created_at")

    total_products = crops.count()

    available_products = crops.filter(
        quantity__gt=0
    ).count()

    out_of_stock_products = crops.filter(
        quantity__lte=0
    ).count()

    low_stock_products = crops.filter(
        quantity__gt=0,
        quantity__lte=5
    )

    context = {
        "profile": profile,
        "crops": crops,
        "total_products": total_products,
        "available_products": available_products,
        "out_of_stock_products": out_of_stock_products,
        "low_stock_products": low_stock_products,
        "low_stock_count": low_stock_products.count(),
    }

    return render(
        request,
        "ks_market/farmer_dashboard.html",
        context
    )

@login_required
def customer_dashboard(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    recent_orders = Order.objects.filter(
        customer=request.user
    ).order_by("-created_at")[:5]

    addresses = get_customer_addresses(request.user)

    context = {
        "recent_orders": recent_orders,
        "addresses": addresses,
        "orders_count": Order.objects.filter(
            customer=request.user
        ).count(),
        "cart_count": CartItem.objects.filter(
            customer=request.user
        ).count(),
        "default_address": addresses.filter(
            is_default=True
        ).first(),
    }

    return render(
        request,
        "ks_market/customer_dashboard.html",
        context,
    )


# ==================================================
# FARMER PROOF
# ==================================================

@staff_member_required
def admin_farmer_proof(request, verification_id):

    verification = get_object_or_404(
        FarmerVerification,
        pk=verification_id,
    )

    file_handle = verification.proof_file.open("rb")

    return FileResponse(
        file_handle,
        as_attachment=True,
        filename=os.path.basename(verification.proof_file.name),
    )


# ==================================================
# CROPS
# ==================================================

@login_required
def add_crop(request):
    """Allow only approved farmers to add crops."""

    profile = getattr(request.user, "profile", None)

    if profile is None or profile.role != "farmer":
        return redirect(get_dashboard_url(request.user))

    if profile.verification_status != "approved":
        messages.error(
            request,
            "Your farmer account must be approved before you can add crops.",
        )
        return redirect("farmer_dashboard")

    if request.method == "POST":
        form = CropForm(request.POST, request.FILES)

        if form.is_valid():
            crop = form.save(commit=False)
            crop.farmer = request.user
            crop.save()

            messages.success(
                request,
                "Your crop has been added successfully!",
            )

            return redirect("my_products")

    else:
        form = CropForm()

    return render(
        request,
        "ks_market/add_crop.html",
        {"form": form},
    )


@login_required
def my_products(request):

    profile = getattr(request.user, "profile", None)

    if profile is None or profile.role != "farmer":
        return redirect(get_dashboard_url(request.user))

    products = Crop.objects.filter(
        farmer=request.user
    ).order_by("-created_at")

    context = {
        "products": products,
        "total_products": products.count(),
        "available_products": products.filter(
            quantity__gt=0
        ).count(),
    }

    return render(
        request,
        "ks_market/my_products.html",
        context,
    )


def marketplace(request):

    crops = Crop.objects.filter(
        farmer__profile__role="farmer",
        farmer__profile__verification_status="approved",
    ).order_by("-created_at")

    return render(
        request,
        "ks_market/marketplace.html",
        {"crops": crops},
    )


def crop_detail(request, crop_id):

    crop = get_object_or_404(
        Crop.objects.select_related("farmer"),
        id=crop_id,
        farmer__profile__role="farmer",
        farmer__profile__verification_status="approved",
    )

    return render(
        request,
        "ks_market/crop_detail.html",
        {"crop": crop},
    )


# ==================================================
# CART
# ==================================================

@login_required
@require_POST
def add_to_cart(request, crop_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    quantity = get_valid_quantity(
        request.POST.get("quantity", "0.5")
    )

    if quantity is None:

        messages.error(
            request,
            "Quantity must be at least 0.5 kg and increase in steps of 0.5 kg.",
        )

        return redirect("crop_detail", crop_id=crop_id)

    with transaction.atomic():

        crop = get_locked_approved_crop(crop_id)

        if not crop:

            messages.error(
                request,
                "This crop is no longer available from an approved farmer.",
            )

            return redirect("marketplace")

        cart_item = CartItem.objects.filter(
            customer=request.user,
            crop=crop,
        ).first()

        existing_quantity = (
            cart_item.quantity if cart_item else ZERO_KG
        )

        new_quantity = existing_quantity + quantity

        if new_quantity > crop.quantity:

            messages.error(
                request,
                f"Only {crop.quantity} kg is available in total. "
                f"Your cart already contains {existing_quantity} kg.",
            )

            return redirect("crop_detail", crop_id=crop.id)

        if cart_item:

            cart_item.quantity = new_quantity
            cart_item.save(update_fields=["quantity"])

        else:

            CartItem.objects.create(
                customer=request.user,
                crop=crop,
                quantity=quantity,
            )

    messages.success(
        request,
        f"{quantity} kg of {crop.crop_name} added to your cart.",
    )

    return redirect("cart")


@login_required
def cart(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    cart_items = CartItem.objects.filter(
        customer=request.user
    ).select_related(
        "crop",
        "crop__farmer",
    )

    cart_rows = []
    total = ZERO_KG

    for item in cart_items:

        if not item.crop:
            continue

        subtotal = item.quantity * item.crop.price_per_kg
        total += subtotal

        cart_rows.append({
            "item": item,
            "subtotal": subtotal,
        })

    return render(
        request,
        "ks_market/cart.html",
        {
            "cart_items": cart_items,
            "cart_rows": cart_rows,
            "total": total,
            "total_amount": total,
        },
    )


@login_required
@require_POST
def remove_from_cart(request, item_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    item = get_object_or_404(
        CartItem,
        id=item_id,
        customer=request.user,
    )

    item.delete()

    messages.success(request, "Product removed from cart.")

    return redirect("cart")


@login_required
@require_POST
def update_cart_item(request, item_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    item = get_object_or_404(
        CartItem.objects.select_related("crop"),
        id=item_id,
        customer=request.user,
    )

    if not item.crop:

        item.delete()

        messages.error(
            request,
            "This crop is no longer available.",
        )

        return redirect("cart")

    quantity = get_valid_quantity(
        request.POST.get("quantity", "")
    )

    if quantity is None:

        messages.error(
            request,
            "Quantity must be at least 0.5 kg and increase in steps of 0.5 kg.",
        )

        return redirect("cart")

    with transaction.atomic():

        crop = get_locked_approved_crop(item.crop_id)

        if not crop:

            messages.error(
                request,
                "This crop is no longer available from an approved farmer.",
            )

            return redirect("cart")

        if quantity > crop.quantity:

            messages.error(
                request,
                f"Only {crop.quantity} kg is available.",
            )

        else:

            item.quantity = quantity
            item.save(update_fields=["quantity"])

            messages.success(
                request,
                "Cart quantity updated.",
            )

    return redirect("cart")


# ==================================================
# PURCHASE LIMITS
# ==================================================

def check_purchase_limits(user, cart_items):

    today = timezone.localdate()

    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)

    buyer, _ = BuyerProfile.objects.get_or_create(
        user=user,
        defaults={
            "category": "household",
            "family_members": 1,
        },
    )

    cart_totals = {}

    for item in cart_items:

        crop = item.crop

        if not crop:
            return False, "A crop in your order is no longer available."

        quantity = Decimal(str(item.quantity))

        if (
            not quantity.is_finite()
            or quantity < HALF_KG
            or quantity % HALF_KG != ZERO_KG
        ):
            return False, (
                "Every crop quantity must be in increments of 0.5 kg."
            )

        key = get_crop_lookup_key(crop)

        cart_totals[key] = (
            cart_totals.get(key, ZERO_KG) + quantity
        )

    # EVENT PURCHASES

    if buyer.category == "event":

        approval = SpecialEventApproval.objects.filter(
            user=user,
            approved=True,
            valid_from__lte=today,
            valid_until__gte=today,
        ).order_by("-valid_until").first()

        if not approval:

            return False, (
                "Your event purchase requires admin approval. "
                "Please submit your event proof."
            )

        requested_quantity = sum(
            cart_totals.values(),
            ZERO_KG,
        )

        previous_quantity = OrderItem.objects.filter(
            order__customer=user,
            order__created_at__date__gte=approval.valid_from,
            order__created_at__date__lte=today,
            order__status__in=ACTIVE_ORDER_STATUSES,
        ).aggregate(
            total=Sum("quantity")
        )["total"] or ZERO_KG

        if previous_quantity + requested_quantity > approval.approved_limit_kg:

            remaining = max(
                approval.approved_limit_kg - previous_quantity,
                ZERO_KG,
            )

            return False, (
                f"Your approved event limit is "
                f"{approval.approved_limit_kg} kg. "
                f"Remaining: {remaining} kg."
            )

        return True, ""

    # NORMAL CATEGORY PURCHASES

    for (category, crop_name), requested_quantity in cart_totals.items():

        if category in ["vegetables", "leafy"]:

            period = "weekly"
            period_start = week_start

        elif category == "grains":

            period = "monthly"
            period_start = month_start

        else:
            continue

        previous_quantity = get_previous_crop_quantity(
            user,
            category,
            crop_name,
            period_start,
        )

        total_quantity = previous_quantity + requested_quantity

        custom_limit = BuyerCropLimit.objects.filter(
            user=user,
            category=category,
            period=period,
        ).filter(
            Q(crop_name__iexact=crop_name)
            | Q(crop_name="")
        ).filter(
            Q(valid_until__isnull=True)
            | Q(valid_until__gte=today)
        ).order_by(
            "-valid_until"
        ).first()

        # HOTEL / RESTAURANT

        if buyer.category in ["hotel", "restaurant"]:

            if not custom_limit:

                return False, (
                    "Hotels and restaurants need an "
                    "administrator-approved purchase limit."
                )

            maximum = custom_limit.max_quantity

        # JOINT FAMILY

        elif buyer.category == "joint_family":

            if category in ["vegetables", "leafy"]:

                if 5 <= buyer.family_members <= 8:
                    maximum = Decimal("5.00")

                elif buyer.family_members > 8:

                    if not custom_limit:

                        return False, (
                            "Joint families with more than 8 members "
                            "need an administrator-approved purchase limit."
                        )

                    maximum = custom_limit.max_quantity

                else:
                    maximum = Decimal("3.00")

            elif category == "grains":

                maximum = (
                    Decimal("25.00")
                    if crop_name == "rice"
                    else Decimal("5.00")
                )

            else:
                continue

            if custom_limit:
                maximum = custom_limit.max_quantity

        # HOUSEHOLD

        elif buyer.category == "household":

            if category in ["vegetables", "leafy"]:
                maximum = Decimal("3.00")

            elif category == "grains":

                maximum = (
                    Decimal("25.00")
                    if crop_name == "rice"
                    else Decimal("5.00")
                )

            else:
                continue

            if custom_limit:
                maximum = custom_limit.max_quantity

        else:

            if not custom_limit:

                return False, (
                    "An administrator-approved purchase limit is required."
                )

            maximum = custom_limit.max_quantity

        if total_quantity > maximum:

            pending_request = BuyerVerification.objects.filter(
                user=user,
                requested_category=category,
                requested_crop_name__iexact=crop_name,
                requested_period=period,
                status="pending",
            ).exists()

            if pending_request:

                return False, (
                    f"Your request for {crop_name.title()} is waiting "
                    "for admin approval. You cannot exceed your current "
                    "limit until it is approved."
                )

            if category in ["vegetables", "leafy"]:

                return False, (
                    f"Your weekly limit for {crop_name.title()} is "
                    f"{maximum} kg. You have already ordered "
                    f"{previous_quantity} kg and this purchase contains "
                    f"{requested_quantity} kg. Your total would be "
                    f"{total_quantity} kg. To request more, submit "
                    "supporting proof for admin approval."
                )

            return False, (
                f"Purchase limit exceeded for {crop_name.title()}. "
                f"Your maximum allowed quantity is {maximum} kg "
                f"for this period. Please submit proof for admin approval."
            )

    return True, ""


# ==================================================
# SAVED ADDRESS MANAGEMENT
# ==================================================

@login_required
def address_list(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    addresses = get_customer_addresses(request.user)

    return render(
        request,
        "ks_market/address_list.html",
        {"addresses": addresses},
    )


@login_required
def add_address(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    if request.method == "POST":

        form = AddressForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                address = form.save(commit=False)
                address.customer = request.user

                existing_addresses = Address.objects.filter(
                    customer=request.user
                )

                address.is_default = not existing_addresses.exists()
                address.save()

            messages.success(
                request,
                "Your new address has been saved successfully.",
            )

            return redirect("address_list")

        messages.error(
            request,
            "Please correct the errors in the address form.",
        )

    else:
        form = AddressForm()

    return render(
        request,
        "ks_market/address_form.html",
        {
            "form": form,
            "editing": False,
        },
    )


@login_required
def edit_address(request, address_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    address = get_object_or_404(
        Address,
        pk=address_id,
        customer=request.user,
    )

    if request.method == "POST":

        form = AddressForm(
            request.POST,
            instance=address,
        )

        if form.is_valid():

            with transaction.atomic():

                updated_address = form.save(commit=False)
                updated_address.customer = request.user
                updated_address.save()

                if updated_address.is_default:

                    Address.objects.filter(
                        customer=request.user
                    ).exclude(
                        pk=updated_address.pk
                    ).update(
                        is_default=False
                    )

            messages.success(
                request,
                "Your address has been updated successfully.",
            )

            return redirect("address_list")

        messages.error(
            request,
            "Please correct the errors in the address form.",
        )

    else:
        form = AddressForm(instance=address)

    return render(
        request,
        "ks_market/address_form.html",
        {
            "form": form,
            "editing": True,
            "address": address,
        },
    )


@login_required
@require_POST
def delete_address(request, address_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    with transaction.atomic():

        address = get_object_or_404(
            Address,
            pk=address_id,
            customer=request.user,
        )

        was_default = address.is_default
        address.delete()

        if was_default:

            next_address = Address.objects.filter(
                customer=request.user
            ).order_by("id").first()

            if next_address:

                next_address.is_default = True
                next_address.save(update_fields=["is_default"])

    messages.success(
        request,
        "Address deleted successfully.",
    )

    return redirect("address_list")


@login_required
@require_POST
def set_default_address(request, address_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    with transaction.atomic():

        address = get_object_or_404(
            Address,
            pk=address_id,
            customer=request.user,
        )

        Address.objects.filter(
            customer=request.user
        ).update(
            is_default=False
        )

        address.is_default = True
        address.save(update_fields=["is_default"])

    messages.success(
        request,
        "Default delivery address updated successfully.",
    )

    return redirect("address_list")


# ==================================================
# CART CHECKOUT
# ==================================================

@login_required
def checkout(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    cart_items = CartItem.objects.filter(
        customer=request.user
    ).select_related(
        "crop",
        "crop__farmer",
    )

    if not cart_items.exists():

        messages.error(request, "Your cart is empty.")
        return redirect("cart")

    addresses = get_customer_addresses(request.user)

    default_address = addresses.filter(
        is_default=True
    ).first()

    if request.method == "GET":

        total = ZERO_KG
        cart_rows = []

        for item in cart_items:

            if not item.crop:
                continue

            subtotal = item.quantity * item.crop.price_per_kg
            total += subtotal

            cart_rows.append({
                "item": item,
                "subtotal": subtotal,
            })

        return render(
            request,
            "ks_market/checkout.html",
            {
                "cart_items": cart_items,
                "cart_rows": cart_rows,
                "total": total,
                "addresses": addresses,
                "default_address": default_address,
                "address_form": AddressForm(),
            },
        )

    if request.POST.get("payment_method") != "cod":

        messages.error(
            request,
            "Only Cash on Delivery is currently available.",
        )

        return redirect("checkout")

    selected_address = addresses.filter(
        pk=request.POST.get("address_id")
    ).first()

    if not selected_address:

        messages.error(
            request,
            "Please select a valid delivery address.",
        )

        return redirect("checkout")

    with transaction.atomic():

        get_user_model().objects.select_for_update().get(
            pk=request.user.pk
        )

        current_items = list(
            CartItem.objects.filter(
                customer=request.user
            ).select_related(
                "crop",
                "crop__farmer",
            )
        )

        if not current_items:

            messages.error(request, "Your cart is empty.")
            return redirect("cart")

        allowed, limit_message = check_purchase_limits(
            request.user,
            current_items,
        )

        if not allowed:

            messages.error(request, limit_message)
            return redirect("buyer_profile")

        prepared_items = []

        for item in current_items:

            if not item.crop_id:

                messages.error(
                    request,
                    "A product in your cart is no longer available.",
                )

                return redirect("cart")

            crop = get_locked_approved_crop(item.crop_id)

            if not crop:

                messages.error(
                    request,
                    "A product in your cart is no longer available "
                    "from an approved farmer.",
                )

                return redirect("cart")

            quantity = get_valid_quantity(item.quantity)

            if quantity is None:

                messages.error(
                    request,
                    "Every crop quantity must be in increments of 0.5 kg.",
                )

                return redirect("cart")

            if quantity > crop.quantity:

                messages.error(
                    request,
                    f"Insufficient stock for {crop.crop_name}. "
                    f"Available quantity: {crop.quantity} kg.",
                )

                return redirect("cart")

            subtotal = quantity * crop.price_per_kg

            prepared_items.append(
                (crop, quantity, subtotal)
            )

        order = create_order_from_prepared_items(
            request.user,
            selected_address,
            prepared_items,
        )

        CartItem.objects.filter(
            customer=request.user
        ).delete()

    messages.success(
        request,
        "Your order has been placed successfully!",
    )

    return redirect("order_success", order_id=order.id)


# ==================================================
# BUY NOW
# ==================================================

@login_required
def buy_now(request, crop_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    crop = get_object_or_404(
        Crop.objects.select_related("farmer"),
        pk=crop_id,
        farmer__profile__role="farmer",
        farmer__profile__verification_status="approved",
    )

    if request.method == "GET":

        raw_quantity = request.GET.get("quantity", "0.5")
        quantity = get_valid_quantity(raw_quantity)

        if quantity is None:

            messages.error(
                request,
                "Buy Now quantity must be at least 0.5 kg "
                "and increase in steps of 0.5 kg.",
            )

            return redirect("crop_detail", crop_id=crop.id)

        if quantity > crop.quantity:

            messages.error(
                request,
                f"Only {crop.quantity} kg is available.",
            )

            return redirect("crop_detail", crop_id=crop.id)

        addresses = get_customer_addresses(request.user)

        default_address = addresses.filter(
            is_default=True
        ).first()

        return render(
            request,
            "ks_market/buy_now.html",
            {
                "crop": crop,
                "quantity": quantity,
                "total": quantity * crop.price_per_kg,
                "addresses": addresses,
                "default_address": default_address,
            },
        )

    if request.POST.get("payment_method") != "cod":

        messages.error(
            request,
            "Only Cash on Delivery is currently available.",
        )

        return redirect("buy_now", crop_id=crop.id)

    quantity = get_valid_quantity(
        request.POST.get("quantity", "")
    )

    if quantity is None:

        messages.error(
            request,
            "Quantity must be at least 0.5 kg and increase in steps of 0.5 kg.",
        )

        return redirect("buy_now", crop_id=crop.id)

    selected_address = get_customer_addresses(
        request.user
    ).filter(
        pk=request.POST.get("address_id")
    ).first()

    if not selected_address:

        messages.error(
            request,
            "Please select a valid delivery address.",
        )

        return redirect("buy_now", crop_id=crop.id)

    with transaction.atomic():

        get_user_model().objects.select_for_update().get(
            pk=request.user.pk
        )

        locked_crop = get_locked_approved_crop(crop_id)

        if not locked_crop:

            messages.error(
                request,
                "This crop is no longer available from an approved farmer.",
            )

            return redirect("marketplace")

        if quantity > locked_crop.quantity:

            messages.error(
                request,
                f"Only {locked_crop.quantity} kg is available.",
            )

            return redirect("buy_now", crop_id=crop.id)

        lookup_key = get_crop_lookup_key(locked_crop)

        existing_cart_items = list(
            CartItem.objects.filter(
                customer=request.user,
                crop__category=lookup_key[0],
                crop__crop_name__iexact=locked_crop.crop_name.strip(),
            ).select_related("crop")
        )

        limit_items = existing_cart_items + [
            SimpleNamespace(
                crop=locked_crop,
                quantity=quantity,
            )
        ]

        allowed, limit_message = check_purchase_limits(
            request.user,
            limit_items,
        )

        if not allowed:

            messages.error(request, limit_message)
            return redirect("buyer_profile")

        subtotal = quantity * locked_crop.price_per_kg

        order = create_order_from_prepared_items(
            request.user,
            selected_address,
            [
                (
                    locked_crop,
                    quantity,
                    subtotal,
                )
            ],
        )

    messages.success(
        request,
        "Your Buy Now order has been placed successfully!",
    )

    return redirect("order_success", order_id=order.id)


# ==================================================
# ORDER PAGES
# ==================================================

@login_required
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user,
    )

    return render(
        request,
        "ks_market/order_success.html",
        {"order": order},
    )


@login_required
def my_orders(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    orders = Order.objects.filter(
        customer=request.user
    ).prefetch_related(
        "items"
    ).order_by(
        "-created_at"
    )

    return render(
        request,
        "ks_market/my_orders.html",
        {"orders": orders},
    )


@login_required
def order_detail(request, order_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    order = get_object_or_404(
        Order.objects.prefetch_related("items"),
        id=order_id,
        customer=request.user,
    )

    cancellation_window = get_order_cancellation_window(order)

    cancellation_deadline = (
        order.created_at + cancellation_window
    )

    can_cancel = (
        order.status == "placed"
        and timezone.now() <= cancellation_deadline
    )

    context = {
        "order": order,
        "can_cancel": can_cancel,
        "cancellation_minutes": int(
            cancellation_window.total_seconds() // 60
        ),
    }

    return render(
        request,
        "ks_market/order_detail.html",
        context,
    )


# ==================================================
# ORDER CANCELLATION
# ==================================================

@login_required
@require_POST
def cancel_order(request, order_id):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    with transaction.atomic():

        order = get_object_or_404(
            Order.objects.select_for_update(),
            id=order_id,
            customer=request.user,
        )

        if order.status != "placed":

            messages.error(
                request,
                "This order can no longer be cancelled.",
            )

            return redirect(
                "order_detail",
                order_id=order.id,
            )

        cancellation_window = get_order_cancellation_window(order)

        cancellation_deadline = (
            order.created_at + cancellation_window
        )

        if timezone.now() > cancellation_deadline:

            messages.error(
                request,
                "The cancellation period has expired. "
                "Normal orders can be cancelled within 30 minutes "
                "and large orders within 1 hour.",
            )

            return redirect(
                "order_detail",
                order_id=order.id,
            )

        order_items = list(
            order.items.select_related("crop").all()
        )

        for item in order_items:

            if item.crop_id:

                Crop.objects.filter(
                    pk=item.crop_id
                ).update(
                    quantity=F("quantity") + item.quantity
                )

        order.status = "cancelled"

        order.save(
            update_fields=["status"]
        )

    messages.success(
        request,
        "Your order has been cancelled successfully. "
        "The product quantities have been returned to stock.",
    )

    return redirect(
        "order_detail",
        order_id=order.id,
    )


# ==================================================
# BUYER PROFILE
# ==================================================

@login_required
def buyer_profile(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    profile, created = BuyerProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "category": "household",
            "family_members": 1,
        },
    )

    if request.method == "POST":

        form = BuyerProfileForm(
            request.POST,
            instance=profile,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Buyer profile updated successfully.",
            )

            return redirect("buyer_profile")

    else:

        form = BuyerProfileForm(instance=profile)

    return render(
        request,
        "ks_market/buyer_profile.html",
        {
            "form": form,
            "profile": profile,
        },
    )


# ==================================================
# BUYER PROOF SUBMISSION
# ==================================================

@login_required
def submit_buyer_verification(request):

    if not customer_only(request):
        return redirect(get_dashboard_url(request.user))

    if request.method == "POST":

        form = BuyerVerificationForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            verification = form.save(commit=False)
            verification.user = request.user
            verification.status = "pending"
            verification.valid_until = None
            verification.save()

            messages.success(
                request,
                "Your proof has been submitted. "
                "You can use the extra quantity only after admin approval.",
            )

            return redirect("buyer_profile")

    else:

        form = BuyerVerificationForm()

    return render(
        request,
        "ks_market/submit_buyer_verification.html",
        {"form": form},
    )

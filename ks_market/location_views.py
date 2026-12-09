
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect

from .models import UserProfile, BuyerProfile


@login_required
def manage_location(request):

    profile = UserProfile.objects.get(user=request.user)

    if profile.role == "customer":
        buyer_profile, created = BuyerProfile.objects.get_or_create(
            user=request.user
        )
        current_address = buyer_profile.delivery_location
        current_latitude = buyer_profile.delivery_latitude
        current_longitude = buyer_profile.delivery_longitude
    else:
        buyer_profile = None
        current_address = profile.location
        current_latitude = profile.latitude
        current_longitude = profile.longitude

    if request.method == "POST":
        address = request.POST.get("address", "").strip()
        latitude = request.POST.get("latitude", "").strip()
        longitude = request.POST.get("longitude", "").strip()

        if not address or not latitude or not longitude:
            messages.error(
                request,
                "Please select a location on the map before saving."
            )
        else:
            try:
                latitude = Decimal(latitude)
                longitude = Decimal(longitude)

                if not (
                    Decimal("-90") <= latitude <= Decimal("90")
                    and Decimal("-180") <= longitude <= Decimal("180")
                ):
                    raise InvalidOperation

            except InvalidOperation:
                messages.error(
                    request,
                    "Invalid map coordinates. Please select the location again."
                )
            else:
                if profile.role == "customer":
                    buyer_profile.delivery_location = address
                    buyer_profile.delivery_latitude = latitude
                    buyer_profile.delivery_longitude = longitude
                    buyer_profile.save()
                else:
                    profile.location = address
                    profile.latitude = latitude
                    profile.longitude = longitude
                    profile.save()

                messages.success(
                    request,
                    "Your location has been saved successfully."
                )

                if profile.role == "farmer":
                    return redirect("farmer_dashboard")

                return redirect("customer_dashboard")

    return render(
        request,
        "ks_market/location_settings.html",
        {
            "current_address": current_address,
            "current_latitude": current_latitude,
            "current_longitude": current_longitude,
            "user_role": profile.role,
        }
    )

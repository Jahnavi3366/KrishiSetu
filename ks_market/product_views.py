
from django.shortcuts import render, get_object_or_404

from .models import Crop


def crop_detail(request, crop_id):
    crop = get_object_or_404(
        Crop.objects.select_related("farmer", "farmer__profile"),
        id=crop_id,
        farmer__profile__role="farmer",
        farmer__profile__verification_status="approved"
    )

    return render(
        request,
        "ks_market/crop_detail.html",
        {"crop": crop}
    )

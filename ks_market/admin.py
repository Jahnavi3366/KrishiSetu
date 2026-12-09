
from datetime import timedelta

from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django.urls import reverse

from .models import (
    UserProfile,
    FarmerVerification,
    Crop,
    CartItem,
    Order,
    OrderItem,
    BuyerProfile,
    Address,
    BuyerVerification,
    BuyerCropLimit,
    SpecialEventApproval,
)


# -----------------------------------------
# USER PROFILE ADMIN
# -----------------------------------------

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "krishisetu_id",
        "role",
        "phone",
        "location",
        "verification_status",
    )

    list_filter = (
        "role",
        "verification_status",
    )

    search_fields = (
        "user__username",
        "krishisetu_id",
        "phone",
    )


# -----------------------------------------
# FARMER VERIFICATION ADMIN
# -----------------------------------------

@admin.register(FarmerVerification)
class FarmerVerificationAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "uploaded_at",
        "proof_link",
    )

    search_fields = (
        "user__username",
    )

    def proof_link(self, obj):

        if obj.proof_file:
            url = reverse(
                "admin_farmer_proof",
                args=[obj.id]
            )

            return format_html(
                '<a href="{}" target="_blank">View Private Proof</a>',
                url
            )

        return "No document"

    proof_link.short_description = "Verification Document"

    actions = [
        "approve_farmers",
        "reject_farmers",
    ]

    @admin.action(description="Approve selected farmers")
    def approve_farmers(self, request, queryset):

        updated = 0

        for verification in queryset:

            updated += UserProfile.objects.filter(
                user=verification.user,
                role="farmer"
            ).update(
                verification_status="approved"
            )

        self.message_user(
            request,
            f"{updated} farmer(s) approved successfully.",
            messages.SUCCESS
        )

    @admin.action(description="Reject selected farmers")
    def reject_farmers(self, request, queryset):

        updated = 0

        for verification in queryset:

            updated += UserProfile.objects.filter(
                user=verification.user,
                role="farmer"
            ).update(
                verification_status="rejected"
            )

        self.message_user(
            request,
            f"{updated} farmer(s) rejected.",
            messages.WARNING
        )


# -----------------------------------------
# CROP ADMIN
# -----------------------------------------

@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):

    list_display = (
        "crop_name",
        "farmer",
        "category",
        "quantity",
        "price_per_kg",
        "is_organic",
        "created_at",
    )

    list_filter = (
        "category",
        "is_organic",
        "farming_method",
        "quality_grade",
    )

    search_fields = (
        "crop_name",
        "farmer__username",
        "location",
    )


# -----------------------------------------
# CART ADMIN
# -----------------------------------------

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):

    list_display = (
        "customer",
        "crop",
        "quantity",
        "added_at",
    )

    search_fields = (
        "customer__username",
        "crop__crop_name",
    )


# -----------------------------------------
# ADDRESS ADMIN
# -----------------------------------------

@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):

    list_display = (
        "customer",
        "label",
        "recipient_name",
        "phone",
        "city",
        "state",
        "pincode",
        "is_default",
        "updated_at",
    )

    list_filter = (
        "label",
        "is_default",
        "city",
        "state",
    )

    search_fields = (
        "customer__username",
        "recipient_name",
        "phone",
        "city",
        "pincode",
        "address_line",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


# -----------------------------------------
# ORDER ADMIN
# -----------------------------------------

class OrderItemInline(admin.TabularInline):

    model = OrderItem
    extra = 0

    readonly_fields = (
        "crop",
        "farmer",
        "crop_name",
        "crop_variety",
        "crop_category",
        "quantity",
        "price_per_kg",
        "subtotal",
    )

    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "order_number",
        "customer",
        "total_amount",
        "payment_method",
        "payment_status",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "payment_method",
        "payment_status",
        "created_at",
    )

    search_fields = (
        "order_number",
        "customer__username",
        "delivery_recipient_name",
        "delivery_phone",
    )

    readonly_fields = (
        "order_number",
        "created_at",
    )

    inlines = [
        OrderItemInline,
    ]


# -----------------------------------------
# BUYER PROFILE ADMIN
# -----------------------------------------

@admin.register(BuyerProfile)
class BuyerProfileAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "category",
        "family_members",
        "created_at",
    )

    list_filter = (
        "category",
    )

    search_fields = (
        "user__username",
    )


# -----------------------------------------
# BUYER VERIFICATION ADMIN
# -----------------------------------------

@admin.register(BuyerVerification)
class BuyerVerificationAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "purpose",
        "requested_category",
        "requested_crop_name",
        "requested_max_quantity",
        "requested_period",
        "status",
        "valid_until",
        "submitted_at",
    )

    list_filter = (
        "status",
        "requested_category",
        "requested_period",
        "submitted_at",
    )

    search_fields = (
        "user__username",
        "purpose",
        "requested_crop_name",
    )

    readonly_fields = (
        "user",
        "submitted_at",
    )

    actions = [
        "approve_verifications",
        "reject_verifications",
    ]

    @admin.action(description="Approve selected buyer proof requests")
    def approve_verifications(self, request, queryset):

        approved_count = 0
        skipped_count = 0

        for verification in queryset:

            if not (
                verification.requested_category
                and verification.requested_crop_name
                and verification.requested_max_quantity
                and verification.requested_period
                and verification.proof_file
            ):
                skipped_count += 1
                continue

            if verification.status == "rejected":
                skipped_count += 1
                continue

            expiry_date = (
                verification.valid_until
                or timezone.localdate() + timedelta(days=180)
            )

            BuyerCropLimit.objects.update_or_create(
                user=verification.user,
                category=verification.requested_category,
                crop_name=verification.requested_crop_name.strip(),
                period=verification.requested_period,
                defaults={
                    "max_quantity": verification.requested_max_quantity,
                    "valid_until": expiry_date,
                    "approved_by": request.user,
                }
            )

            verification.status = "approved"
            verification.valid_until = expiry_date

            verification.save(
                update_fields=[
                    "status",
                    "valid_until",
                ]
            )

            approved_count += 1

        self.message_user(
            request,
            f"Approved: {approved_count}. "
            f"Skipped: {skipped_count}. "
            "Approved limits are now active.",
            messages.SUCCESS
        )

    @admin.action(description="Reject selected buyer proof requests")
    def reject_verifications(self, request, queryset):

        updated = queryset.exclude(
            status="approved"
        ).update(
            status="rejected"
        )

        self.message_user(
            request,
            f"{updated} buyer proof request(s) rejected.",
            messages.WARNING
        )


# -----------------------------------------
# BUYER CUSTOM PURCHASE LIMIT ADMIN
# -----------------------------------------

@admin.register(BuyerCropLimit)
class BuyerCropLimitAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "category",
        "crop_name",
        "max_quantity",
        "period",
        "valid_until",
        "approved_by",
    )

    list_filter = (
        "category",
        "period",
    )

    search_fields = (
        "user__username",
        "crop_name",
    )

    readonly_fields = (
        "approved_by",
    )

    def save_model(self, request, obj, form, change):

        if not obj.approved_by:
            obj.approved_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change
        )


# -----------------------------------------
# SPECIAL EVENT APPROVAL ADMIN
# -----------------------------------------

@admin.register(SpecialEventApproval)
class SpecialEventApprovalAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "event_name",
        "event_date",
        "approved",
        "approved_limit_kg",
        "valid_from",
        "valid_until",
        "approved_by",
    )

    list_filter = (
        "approved",
        "event_date",
    )

    search_fields = (
        "user__username",
        "event_name",
    )

    readonly_fields = (
        "approved_by",
    )

    def save_model(self, request, obj, form, change):

        if obj.approved:
            obj.approved_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change
        )

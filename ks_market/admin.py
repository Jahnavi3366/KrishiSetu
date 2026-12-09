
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


# =====================================================
# KRISHISETU ADMIN BRANDING
# =====================================================

admin.site.site_header = "KRISHISETU | ADMINISTRATION"
admin.site.site_title = "KrishiSetu Admin"
admin.site.index_title = "Marketplace Management Dashboard"

admin.site.empty_value_display = "—"


# =====================================================
# COMMON ADMIN HELPERS
# =====================================================

def status_badge(value):
    """Display a compact coloured status label."""

    label = str(value or "Unknown")
    key = label.lower().replace("_", " ")

    colors = {
        "approved": ("#e8f5e9", "#1b5e20"),
        "active": ("#e8f5e9", "#1b5e20"),
        "delivered": ("#e8f5e9", "#1b5e20"),
        "completed": ("#e8f5e9", "#1b5e20"),
        "paid": ("#e8f5e9", "#1b5e20"),

        "pending": ("#fff8e1", "#8a5a00"),
        "processing": ("#e3f2fd", "#0d47a1"),
        "shipped": ("#e3f2fd", "#0d47a1"),

        "rejected": ("#ffebee", "#b71c1c"),
        "cancelled": ("#ffebee", "#b71c1c"),
        "failed": ("#ffebee", "#b71c1c"),

        "unpaid": ("#fff3e0", "#e65100"),
    }

    background, foreground = colors.get(
        key,
        ("#eeeeee", "#424242")
    )

    return format_html(
        '<span style="'
        'display:inline-block;'
        'padding:5px 11px;'
        'border-radius:20px;'
        'background-color:{};'
        'color:{};'
        'font-size:11px;'
        'font-weight:700;'
        'white-space:nowrap;'
        '">{}</span>',
        background,
        foreground,
        label.replace("_", " ").title()
    )


class KrishiSetuAdminMixin:
    """Common settings for organized admin listing pages."""

    list_per_page = 25
    show_full_result_count = False
    save_on_top = True


# =====================================================
# USER PROFILE ADMIN
# =====================================================

@admin.register(UserProfile)
class UserProfileAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "user",
        "krishisetu_id",
        "role_badge",
        "phone",
        "location",
        "verification_badge",
    )

    list_filter = (
        "role",
        "verification_status",
    )

    search_fields = (
        "user__username",
        "user__email",
        "krishisetu_id",
        "phone",
        "location",
    )

    list_select_related = ("user",)

    ordering = ("-id",)

    @admin.display(description="Account Type", ordering="role")
    def role_badge(self, obj):
        return status_badge(obj.role)

    @admin.display(
        description="Verification",
        ordering="verification_status"
    )
    def verification_badge(self, obj):
        return status_badge(obj.verification_status)


# =====================================================
# FARMER VERIFICATION ADMIN
# =====================================================

@admin.register(FarmerVerification)
class FarmerVerificationAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "user",
        "uploaded_at",
        "proof_link",
    )

    list_filter = (
        "uploaded_at",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    list_select_related = ("user",)

    ordering = ("-uploaded_at",)

    def proof_link(self, obj):

        if obj.proof_file:
            url = reverse(
                "admin_farmer_proof",
                args=[obj.id]
            )

            return format_html(
                '<a href="{}" target="_blank" '
                'rel="noopener noreferrer" '
                'style="font-weight:700;color:#176b42;">'
                'View Private Proof ↗</a>',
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


# =====================================================
# CROP ADMIN
# =====================================================

@admin.register(Crop)
class CropAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "crop_name",
        "farmer",
        "category",
        "quantity",
        "price_per_kg",
        "organic_badge",
        "created_at",
    )

    list_filter = (
        "category",
        "is_organic",
        "farming_method",
        "quality_grade",
        "created_at",
    )

    search_fields = (
        "crop_name",
        "farmer__username",
        "location",
        "variety",
    )

    list_select_related = ("farmer",)

    ordering = ("-created_at",)

    @admin.display(description="Organic", ordering="is_organic")
    def organic_badge(self, obj):
        return status_badge(
            "Organic" if obj.is_organic else "Conventional"
        )


# =====================================================
# CART ADMIN
# =====================================================

@admin.register(CartItem)
class CartItemAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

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

    list_filter = (
        "added_at",
    )

    list_select_related = (
        "customer",
        "crop",
    )

    ordering = ("-added_at",)


# =====================================================
# ADDRESS ADMIN
# =====================================================

@admin.register(Address)
class AddressAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "customer",
        "label",
        "recipient_name",
        "phone",
        "city",
        "state",
        "pincode",
        "default_badge",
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

    list_select_related = ("customer",)

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = ("-updated_at",)

    @admin.display(description="Default Address", ordering="is_default")
    def default_badge(self, obj):
        return status_badge(
            "Default" if obj.is_default else "Other"
        )


# =====================================================
# ORDER ITEM INLINE
# =====================================================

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
    show_change_link = True


# =====================================================
# ORDER ADMIN
# =====================================================

@admin.register(Order)
class OrderAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "order_number",
        "customer",
        "total_amount",
        "payment_method",
        "payment_badge",
        "order_status_badge",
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

    list_select_related = ("customer",)

    readonly_fields = (
        "order_number",
        "created_at",
    )

    ordering = ("-created_at",)

    date_hierarchy = "created_at"

    inlines = [
        OrderItemInline,
    ]

    @admin.display(
        description="Payment Status",
        ordering="payment_status"
    )
    def payment_badge(self, obj):
        return status_badge(obj.payment_status)

    @admin.display(
        description="Order Status",
        ordering="status"
    )
    def order_status_badge(self, obj):
        return status_badge(obj.status)


# =====================================================
# BUYER PROFILE ADMIN
# =====================================================

@admin.register(BuyerProfile)
class BuyerProfileAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "user",
        "category",
        "family_members",
        "created_at",
    )

    list_filter = (
        "category",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    list_select_related = ("user",)

    ordering = ("-created_at",)


# =====================================================
# BUYER VERIFICATION ADMIN
# =====================================================

@admin.register(BuyerVerification)
class BuyerVerificationAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "user",
        "purpose",
        "requested_category",
        "requested_crop_name",
        "requested_max_quantity",
        "requested_period",
        "review_status",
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

    list_select_related = ("user",)

    readonly_fields = (
        "user",
        "submitted_at",
    )

    ordering = ("-submitted_at",)

    actions = [
        "approve_verifications",
        "reject_verifications",
    ]

    @admin.display(description="Review Status", ordering="status")
    def review_status(self, obj):
        return status_badge(obj.status)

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


# =====================================================
# BUYER CUSTOM PURCHASE LIMIT ADMIN
# =====================================================

@admin.register(BuyerCropLimit)
class BuyerCropLimitAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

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
        "valid_until",
    )

    search_fields = (
        "user__username",
        "crop_name",
    )

    list_select_related = (
        "user",
        "approved_by",
    )

    readonly_fields = (
        "approved_by",
    )

    ordering = ("-valid_until",)

    def save_model(self, request, obj, form, change):

        if not obj.approved_by:
            obj.approved_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change
        )


# =====================================================
# SPECIAL EVENT APPROVAL ADMIN
# =====================================================

@admin.register(SpecialEventApproval)
class SpecialEventApprovalAdmin(KrishiSetuAdminMixin, admin.ModelAdmin):

    list_display = (
        "user",
        "event_name",
        "event_date",
        "approval_badge",
        "approved_limit_kg",
        "valid_from",
        "valid_until",
        "approved_by",
    )

    list_filter = (
        "approved",
        "event_date",
        "valid_from",
        "valid_until",
    )

    search_fields = (
        "user__username",
        "event_name",
    )

    list_select_related = (
        "user",
        "approved_by",
    )

    readonly_fields = (
        "approved_by",
    )

    ordering = ("-event_date",)

    def save_model(self, request, obj, form, change):

        if obj.approved:
            obj.approved_by = request.user

        super().save_model(
            request,
            obj,
            form,
            change
        )

    @admin.display(description="Approval", ordering="approved")
    def approval_badge(self, obj):
        return status_badge(
            "Approved" if obj.approved else "Pending"
        )

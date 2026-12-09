
import uuid

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.contrib.auth.models import User


# Private storage for verification documents
private_storage = FileSystemStorage(
    location=settings.BASE_DIR / "private_uploads"
)


class UserProfile(models.Model):

    ROLE_CHOICES = [
        ("farmer", "Farmer"),
        ("customer", "Customer"),
    ]

    VERIFICATION_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    krishisetu_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    phone = models.CharField(max_length=15)

    location = models.CharField(
        max_length=200,
        blank=True
    )

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default="pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.krishisetu_id:
            self.krishisetu_id = (
                "KSETU-" + uuid.uuid4().hex[:8].upper()
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class FarmerVerification(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="farmer_verification"
    )

    proof_file = models.FileField(
        upload_to="farmer_proofs/",
        storage=private_storage
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Farmer proof - {self.user.username}"


class Crop(models.Model):

    CATEGORY_CHOICES = [
        ("vegetables", "Vegetables"),
        ("fruits", "Fresh Fruits"),
        ("grains", "Grains"),
        ("leafy", "Green Leafy Vegetables"),
    ]

    FARMING_METHOD_CHOICES = [
        ("conventional", "Conventional Farming"),
        ("natural", "Natural Farming"),
        ("organic", "Organic Farming"),
    ]

    QUALITY_CHOICES = [
        ("standard", "Standard Quality"),
        ("premium", "Premium Quality"),
    ]

    farmer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="crops"
    )

    crop_name = models.CharField(max_length=100)

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES
    )

    description = models.TextField()

    variety = models.CharField(
        max_length=100,
        blank=True
    )

    harvest_date = models.DateField(
        null=True,
        blank=True
    )

    farming_method = models.CharField(
        max_length=30,
        choices=FARMING_METHOD_CHOICES,
        default="conventional"
    )

    quality_grade = models.CharField(
        max_length=20,
        choices=QUALITY_CHOICES,
        default="standard"
    )

    shelf_life_days = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    storage_instructions = models.TextField(blank=True)

    additional_notes = models.TextField(blank=True)

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    price_per_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    location = models.CharField(max_length=200)

    image = models.ImageField(upload_to="crops/")

    is_organic = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.crop_name


class CartItem(models.Model):

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="cart_items"
    )

    crop = models.ForeignKey(
        Crop,
        on_delete=models.CASCADE,
        related_name="cart_items"
    )

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1
    )

    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["customer", "crop"],
                name="unique_customer_crop_cart"
            )
        ]

    def __str__(self):
        return (
            f"{self.customer.username} - "
            f"{self.crop.crop_name}"
        )


class BuyerProfile(models.Model):

    CATEGORY_CHOICES = [
        ("household", "Regular Household"),
        ("joint_family", "Joint Family"),
        ("hotel", "Hotel"),
        ("restaurant", "Restaurant"),
        ("event", "Special Event / Function"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="buyer_profile"
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default="household"
    )

    family_members = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.get_category_display()}"
        )


class Address(models.Model):

    LABEL_CHOICES = [
        ("home", "Home"),
        ("office", "Office"),
        ("other", "Other"),
    ]

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="saved_addresses"
    )

    label = models.CharField(
        max_length=20,
        choices=LABEL_CHOICES,
        default="home"
    )

    recipient_name = models.CharField(max_length=100)

    phone = models.CharField(max_length=15)

    address_line = models.CharField(max_length=250)

    landmark = models.CharField(
        max_length=150,
        blank=True
    )

    city = models.CharField(max_length=100)

    state = models.CharField(max_length=100)

    pincode = models.CharField(max_length=10)

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "-updated_at"]

    def save(self, *args, **kwargs):

        if self.is_default:
            Address.objects.filter(
                customer=self.customer,
                is_default=True
            ).exclude(pk=self.pk).update(
                is_default=False
            )

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.recipient_name} - {self.label}"

    @property
    def full_address(self):
        parts = [
            self.address_line,
            self.landmark,
            self.city,
            self.state,
            self.pincode,
        ]

        return ", ".join(
            part for part in parts if part
        )


class Order(models.Model):

    STATUS_CHOICES = [
        ("placed", "Order Placed"),
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    PAYMENT_CHOICES = [
        ("cod", "Cash on Delivery"),
    ]

    customer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="orders"
    )

    order_number = models.CharField(
        max_length=36,
        unique=True,
        editable=False
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default="cod"
    )

    payment_status = models.CharField(
        max_length=20,
        default="pending"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="placed"
    )

    delivery_recipient_name = models.CharField(
        max_length=100,
        blank=True
    )

    delivery_phone = models.CharField(
        max_length=15,
        blank=True
    )

    delivery_address = models.TextField(blank=True)

    delivery_latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    delivery_longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):

        if not self.order_number:
            self.order_number = str(uuid.uuid4())

        super().save(*args, **kwargs)

    def __str__(self):
        return self.order_number


class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items"
    )

    crop = models.ForeignKey(
        Crop,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    farmer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="sales"
    )

    crop_name = models.CharField(max_length=100)

    crop_variety = models.CharField(
        max_length=100,
        blank=True
    )

    crop_category = models.CharField(
        max_length=100,
        blank=True
    )

    crop_description = models.TextField(blank=True)

    farming_method = models.CharField(
        max_length=100,
        blank=True
    )

    quality_grade = models.CharField(
        max_length=100,
        blank=True
    )

    crop_image = models.CharField(
        max_length=255,
        blank=True
    )

    farmer_name = models.CharField(
        max_length=150,
        blank=True
    )

    farmer_location = models.CharField(
        max_length=200,
        blank=True
    )

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    price_per_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    def __str__(self):
        return self.crop_name


class BuyerVerification(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="buyer_verifications"
    )

    proof_file = models.FileField(
        upload_to="buyer_proofs/",
        storage=private_storage
    )

    purpose = models.CharField(max_length=200)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    valid_until = models.DateField(
        null=True,
        blank=True
    )

    requested_category = models.CharField(
        max_length=30,
        choices=[
            ("vegetables", "Vegetables"),
            ("leafy", "Green Leafy Vegetables"),
            ("grains", "Grains"),
        ],
        blank=True
    )

    requested_crop_name = models.CharField(
        max_length=100,
        blank=True
    )

    requested_max_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )

    requested_period = models.CharField(
        max_length=20,
        choices=[
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
        ],
        blank=True
    )

    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.purpose} - {self.status}"
        )


class BuyerCropLimit(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="buyer_crop_limits"
    )

    category = models.CharField(max_length=30)

    crop_name = models.CharField(
        max_length=100,
        blank=True
    )

    max_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    period = models.CharField(
        max_length=20,
        choices=[
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
        ]
    )

    valid_until = models.DateField(
        null=True,
        blank=True
    )

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_buyer_limits"
    )

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.category} - {self.max_quantity} kg"
        )


class SpecialEventApproval(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="special_event_approvals"
    )

    event_name = models.CharField(max_length=150)

    event_date = models.DateField()

    proof_file = models.FileField(
        upload_to="event_proofs/",
        storage=private_storage
    )

    approved = models.BooleanField(default=False)

    approved_limit_kg = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    valid_from = models.DateField(
        null=True,
        blank=True
    )

    valid_until = models.DateField(
        null=True,
        blank=True
    )

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_events"
    )

    def __str__(self):
        return (
            f"{self.user.username} - {self.event_name}"
        )

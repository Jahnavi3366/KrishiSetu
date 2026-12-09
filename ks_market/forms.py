
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import RegexValidator

from .models import (
    Address,
    BuyerProfile,
    BuyerVerification,
)


phone_validator = RegexValidator(
    regex=r"^[0-9+\-\s]{10,15}$",
    message="Enter a valid phone number."
)

pincode_validator = RegexValidator(
    regex=r"^[0-9]{6}$",
    message="Enter a valid 6-digit PIN code."
)


def validate_upload_file(proof):
    if not proof:
        return proof

    allowed = [".pdf", ".jpg", ".jpeg", ".png"]
    extension = "." + proof.name.split(".")[-1].lower()

    if extension not in allowed:
        raise forms.ValidationError(
            "Only PDF, JPG, JPEG and PNG files are allowed."
        )

    if proof.size > 5 * 1024 * 1024:
        raise forms.ValidationError(
            "File size must not exceed 5 MB."
        )

    return proof


class RegistrationForm(UserCreationForm):

    phone = forms.CharField(
        max_length=15,
        validators=[phone_validator]
    )

    role = forms.ChoiceField(
        choices=[
            ("farmer", "Farmer"),
            ("customer", "Customer"),
        ]
    )

    location = forms.CharField(
        max_length=200,
        required=False
    )

    farmer_proof = forms.FileField(required=False)

    farm_latitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    farm_longitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    label = forms.ChoiceField(
        choices=Address.LABEL_CHOICES,
        required=False
    )

    recipient_name = forms.CharField(
        max_length=100,
        required=False
    )

    address_line = forms.CharField(
        max_length=250,
        required=False
    )

    landmark = forms.CharField(
        max_length=150,
        required=False
    )

    city = forms.CharField(
        max_length=100,
        required=False
    )

    state = forms.CharField(
        max_length=100,
        required=False
    )

    pincode = forms.CharField(
        max_length=6,
        required=False,
        validators=[pincode_validator]
    )

    address_latitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    address_longitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
        ]

    def clean_farmer_proof(self):
        proof = self.cleaned_data.get("farmer_proof")

        if self.cleaned_data.get("role") == "farmer" and not proof:
            raise forms.ValidationError(
                "Farmer proof is compulsory."
            )

        return validate_upload_file(proof)

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")

        if role == "customer":

            required_fields = [
                "label",
                "recipient_name",
                "address_line",
                "city",
                "state",
                "pincode",
            ]

            for field in required_fields:
                if not cleaned_data.get(field):
                    self.add_error(
                        field,
                        "This field is required."
                    )

        elif role == "farmer":

            if not cleaned_data.get("location"):
                self.add_error(
                    "location",
                    "Please enter your farm location."
                )

        return cleaned_data


class AddressForm(forms.ModelForm):

    latitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    longitude = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=7,
        widget=forms.HiddenInput()
    )

    phone = forms.CharField(
        max_length=15,
        validators=[phone_validator]
    )

    pincode = forms.CharField(
        max_length=6,
        validators=[pincode_validator]
    )

    landmark = forms.CharField(
        max_length=150,
        required=False
    )

    class Meta:
        model = Address
        fields = [
            "label",
            "recipient_name",
            "phone",
            "address_line",
            "landmark",
            "city",
            "state",
            "pincode",
            "latitude",
            "longitude",
        ]

        widgets = {
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
        }

    def clean(self):
        return super().clean()


class BuyerProfileForm(forms.ModelForm):

    family_members = forms.IntegerField(
        min_value=1,
        initial=1,
        help_text="Enter the number of people in your family."
    )

    class Meta:
        model = BuyerProfile
        fields = [
            "category",
            "family_members",
        ]

        widgets = {
            "category": forms.Select(),
        }

        labels = {
            "category": "Buyer Category",
            "family_members": "Number of Family Members",
        }

    def clean_family_members(self):
        members = self.cleaned_data.get("family_members")

        if members is not None and members < 1:
            raise forms.ValidationError(
                "There must be at least one family member."
            )

        return members


class BuyerVerificationForm(forms.ModelForm):

    class Meta:
        model = BuyerVerification
        fields = [
            "purpose",
            "proof_file",
            "requested_category",
            "requested_crop_name",
            "requested_max_quantity",
            "requested_period",
        ]

        widgets = {
            "purpose": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Explain why you need more quantity."
            }),
            "requested_crop_name": forms.TextInput(attrs={
                "placeholder": "Enter the exact crop name"
            }),
            "requested_max_quantity": forms.NumberInput(attrs={
                "min": "0.01",
                "step": "0.01",
                "placeholder": "Total quantity requested in kg"
            }),
        }

        labels = {
            "purpose": "Reason for requesting extra quantity",
            "proof_file": "Upload supporting proof",
            "requested_category": "Crop category",
            "requested_crop_name": "Crop name",
            "requested_max_quantity": "Total quantity requested (kg)",
            "requested_period": "Request period",
        }

    def clean_proof_file(self):
        proof = self.cleaned_data.get("proof_file")

        if not proof:
            raise forms.ValidationError(
                "Supporting proof is compulsory."
            )

        return validate_upload_file(proof)

    def clean(self):
        cleaned_data = super().clean()

        required_fields = [
            "purpose",
            "requested_category",
            "requested_crop_name",
            "requested_max_quantity",
            "requested_period",
        ]

        for field in required_fields:
            if not cleaned_data.get(field):
                self.add_error(
                    field,
                    "This field is required."
                )

        return cleaned_data

    def clean_requested_max_quantity(self):
        quantity = self.cleaned_data.get("requested_max_quantity")

        if quantity is not None and quantity <= 0:
            raise forms.ValidationError(
                "Requested quantity must be greater than zero."
            )

        return quantity

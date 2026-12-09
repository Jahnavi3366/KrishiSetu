
from django import forms
from .models import Crop


class CropForm(forms.ModelForm):

    class Meta:
        model = Crop

        fields = [
            "crop_name",
            "category",
            "description",
            "variety",
            "harvest_date",
            "farming_method",
            "quality_grade",
            "shelf_life_days",
            "storage_instructions",
            "additional_notes",
            "quantity",
            "price_per_kg",
            "location",
            "image",
            "is_organic",
        ]

        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "harvest_date": forms.DateInput(attrs={"type": "date"}),
            "storage_instructions": forms.Textarea(attrs={"rows": 2}),
            "additional_notes": forms.Textarea(attrs={"rows": 3}),
        }

        labels = {
            "variety": "Crop Variety",
            "harvest_date": "Harvest Date",
            "farming_method": "Farming Method",
            "quality_grade": "Quality Grade",
            "shelf_life_days": "Approximate Shelf Life (Days)",
            "storage_instructions": "Storage Instructions",
            "additional_notes": "Additional Information for Customers",
            "is_organic": "Is this crop organic?",
        }

    def clean_shelf_life_days(self):
        days = self.cleaned_data.get("shelf_life_days")

        if days is not None and days <= 0:
            raise forms.ValidationError(
                "Shelf life must be greater than zero."
            )

        return days

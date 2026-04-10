from django import forms
from django.core.exceptions import ValidationError
from .models import MediaUpload


class MediaUploadForm(forms.ModelForm):
    class Meta:
        model = MediaUpload
        fields = ['file', 'title']

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            raise ValidationError("No file uploaded")

        allowed_extensions = ['jpg', 'jpeg', 'png']
        ext = file.name.split('.')[-1].lower()
        
        if ext not in allowed_extensions:
            raise ValidationError(
                f"Invalid file type. Allowed types: {', '.join(allowed_extensions)}"
            )

        max_size = 10 * 1024 * 1024
        if file.size > max_size:
            raise ValidationError("File size must be less than 10MB")

        return file
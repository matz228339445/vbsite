from django import forms
from core.models import Vid

class VidForm(forms.ModelForm):
    class Meta:
        model = Vid
        fields = ('vid', )
from django import forms
from django.forms import ModelForm

from mailing.models import Mailing


class MailingForm(ModelForm):
    class Meta:
        model = Mailing
        exclude = ("owner",)
        widgets = {
            'first_send_time': forms.DateInput(attrs={'type': 'date'}),
            'end_time': forms.DateInput(attrs={'type': 'date'}),
        }

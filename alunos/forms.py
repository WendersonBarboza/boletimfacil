from django import forms
from django.core.exceptions import ValidationError

from .models import Aluno, Observacao


class AlunoForm(forms.ModelForm):
    class Meta:
        model = Aluno
        fields = ["nome", "email"]
        widgets = {
            "nome": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
        }


class ObservacaoForm(forms.ModelForm):
    def clean_texto(self):
        texto = (self.cleaned_data.get("texto") or "").strip()
        if not texto:
            raise ValidationError("Digite uma observação.")
        return texto

    class Meta:
        model = Observacao
        fields = ["texto"]
        widgets = {
            "texto": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

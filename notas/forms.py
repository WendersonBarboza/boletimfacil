from django import forms
from django.core.exceptions import ValidationError

from .models import Nota


class NotaForm(forms.ModelForm):
    def clean(self):
        cleaned_data = super().clean()
        disciplina = (cleaned_data.get("disciplina") or "").strip()
        cleaned_data["disciplina"] = disciplina

        bimestre = cleaned_data.get("bimestre")
        aluno = getattr(self.instance, "aluno", None)
        if self.instance.pk and aluno and disciplina and bimestre:
            qs = Nota.objects.filter(aluno=aluno, disciplina__iexact=disciplina, bimestre=bimestre)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError("Bimestre já selecionado para essa disciplina.")

        return cleaned_data

    class Meta:
        model = Nota
        fields = ["disciplina", "bimestre", "valor"]
        widgets = {
            "disciplina": forms.TextInput(attrs={"class": "form-control"}),
            "bimestre": forms.Select(attrs={"class": "form-select"}),
            "valor": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "10"}),
        }

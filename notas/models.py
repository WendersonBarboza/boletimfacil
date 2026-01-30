from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from alunos.models import Aluno


class Nota(models.Model):
    class Bimestre(models.IntegerChoices):
        B1 = 1, "1º"
        B2 = 2, "2º"
        B3 = 3, "3º"
        B4 = 4, "4º"

    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE, related_name="notas")
    disciplina = models.CharField(max_length=120)
    bimestre = models.IntegerField(choices=Bimestre.choices)
    valor = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(10)])
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("aluno", "disciplina", "bimestre")

    def __str__(self):
        return f"{self.aluno} - {self.disciplina} ({self.bimestre})"

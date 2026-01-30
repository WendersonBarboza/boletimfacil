from django.conf import settings
from django.db import models


class Turma(models.Model):
    professor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="turmas")
    nome = models.CharField(max_length=120)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("professor", "nome")

    def __str__(self):
        return self.nome

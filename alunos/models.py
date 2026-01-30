from django.conf import settings
from django.db import models

from turmas.models import Turma


class Aluno(models.Model):
    turma = models.ForeignKey(Turma, on_delete=models.CASCADE, related_name="alunos")
    nome = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("turma", "nome")

    def __str__(self):
        return self.nome


class Observacao(models.Model):
    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE, related_name="observacoes")
    texto = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="observacoes_criadas",
    )

    def __str__(self):
        return f"Observação - {self.aluno}"

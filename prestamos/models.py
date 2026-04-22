from django.db import models

class Prestamo(models.Model):
    nombre_deudor = models.CharField(max_length=100)
    cedula = models.CharField(max_length=20)
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=200)

    nombre_fiador = models.CharField(max_length=100, blank=True, null=True)
    cedula_fiador = models.CharField(max_length=20, blank=True, null=True)
    telefono_fiador = models.CharField(max_length=20, blank=True, null=True)
    direccion_fiador = models.CharField(max_length=200, blank=True, null=True)

    monto = models.FloatField()
    porcentaje = models.IntegerField()

    abonado = models.FloatField(default=0)
    estado = models.CharField(max_length=20, default="pendiente")

    def interes(self):
        return self.monto * (self.porcentaje / 100)

    def total_pagar(self):
        return self.monto + self.interes()

    def saldo_restante(self):
        return self.total_pagar() - self.abonado

    def __str__(self):
        return f"{self.nombre_deudor} - {self.cedula}"
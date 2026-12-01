from django.db import models
from dateutil.relativedelta import relativedelta
from decimal import Decimal
from django.utils import timezone
from django.contrib.auth.models import User

class Deudor(models.Model):
    nombre_deudor = models.CharField(max_length=100)
    cedula = models.CharField(max_length=20)
    telefono = models.CharField(max_length=20)
    direccion = models.CharField(max_length=200)
    
    def __str__(self):
        return f"{self.nombre_deudor}"
    
class Fiador(models.Model):
    nombre_fiador = models.CharField(max_length=100)
    cedula_fiador = models.CharField(max_length=20)
    telefono_fiador = models.CharField(max_length=20)
    direccion_fiador = models.CharField(max_length=200)
    
    def __str__(self):
        return f"{self.nombre_fiador}"

class Prestamo(models.Model):
    class Modalidad(models.TextChoices):
        modalidad_1 = 'interes','capital al vencimiento'
        modalidad_2 = 'cuotas','Abonos periódicos a capital'
    monto = models.DecimalField(max_digits=20,decimal_places=2)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2)
    fecha_prestamo = models.DateField()
    fecha_vencimiento = models.DateField(null=True,blank=True)
    fecha_cancelacion = models.DateField(null=True,blank=True)
    modalidad = models.CharField(max_length=20,choices=Modalidad.choices)
    observaciones = models.CharField(max_length=300,blank=True)
    deudor = models.ForeignKey(Deudor,on_delete=models.CASCADE)
    fiador_opcional = models.ForeignKey(Fiador,on_delete=models.CASCADE,null=True,blank=True)
    usuario = models.ForeignKey(User,on_delete=models.CASCADE,) ### he añadido un nuevo cmpo l modelo de prestmos, la que tiene la llave foranea depende de a otra tabla o modelo

    def estado(self):
        if (
            self.saldo_restante() <= 0
            and self.interes_pendiente() <= 0
        ):
            return 'pagado'
        
        if (
            self.modalidad == self.Modalidad.modalidad_1
        and self.fecha_vencimiento
        and self.fecha_vencimiento < timezone.now().date()
        ):
            return 'vencido'
        
        return 'pendiente'

    def intereses_abonados(self):
        total_interes = Decimal('0.00')

        for abono in self.abono_set.all():
            total_interes = abono.interes_abonado + total_interes
        return total_interes
    
    def interes(self):
        return self.monto * (self.porcentaje / Decimal('100'))

    def interes_periodo(self, capital):
        return capital * (self.porcentaje / Decimal('100'))

    def interes_acumulado(self):
        total_interes = Decimal('0.00')
        for interes in self.periodointeres_set.all():
            total_interes += interes.interes_generado

        return total_interes

    def interes_pendiente(self):
        return self.interes_acumulado() - self.intereses_abonados()
    
    def total_pagar(self):
        return self.monto + self.interes()

    def saldo_restante(self):

        total_capital = Decimal('0.00')
        for abono in self.abono_set.all():
            total_capital = abono.capital_abonado + total_capital

        capital_pendiente = self.monto - total_capital
        return capital_pendiente

    def deuda_total_pendiente(self):return self.saldo_restante() + self.interes_pendiente()

    def datos_periodo_actual_cancelacion(self):
        hoy = timezone.now().date()
        
        periodo_actual = self.periodointeres_set.filter(
            fecha_inicio__lte=hoy,
            fecha_fin__gt=hoy
            
        ).exists()

        if periodo_actual:
            return None

        ultimo_periodo = self.periodointeres_set.order_by(
            '-fecha_fin'
        ).first()

        if ultimo_periodo is None:
            return None

        if hoy <= ultimo_periodo.fecha_fin:
            return None

        fecha_inicio = ultimo_periodo.fecha_fin
        fecha_fin = fecha_inicio + relativedelta(months=1)

        if hoy >= fecha_fin:
            return None

        capital_inicial = self.monto

        abonos_periodo = self.abono_set.filter(
            fecha__lt=fecha_fin
        )

        for abono in abonos_periodo:
            capital_inicial -= abono.capital_abonado

        if capital_inicial <= 0:
            return None

        interes_generado = self.interes_periodo(capital_inicial)

        return (
        fecha_inicio,
        fecha_fin,
        capital_inicial,
        interes_generado
    )

    
    def __str__(self):
        return f"{self.deudor.nombre_deudor} - {self.monto}"

class PeriodoInteres(models.Model):
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    capital_inicial = models.DecimalField(max_digits=20,decimal_places=2)
    interes_generado = models.DecimalField(max_digits=20,decimal_places=2)
    prestamo = models.ForeignKey(Prestamo,on_delete=models.CASCADE)

class Abono(models.Model):
    valor = models.DecimalField(default=0,max_digits=20,decimal_places=2)
    capital_abonado = models.DecimalField(default=0,max_digits=20,decimal_places=2)
    interes_abonado = models.DecimalField(default=0,max_digits=20,decimal_places=2)
    fecha = models.DateField()
    prestamo= models.ForeignKey(Prestamo,on_delete=models.CASCADE)
    observacion = models.CharField(max_length=300,blank=True)

    def distribuir_abono(self):
        abono = self.valor
        prestamo = self.prestamo

        interes = self.prestamo.interes_pendiente()
        saldo = self.prestamo.saldo_restante()

        if abono < interes:
            return ('No puedes abonar menos del interes')

        if abono < interes + saldo:
            self.interes_abonado = interes
            self.capital_abonado = abono - interes
            
            return self.interes_abonado, self.capital_abonado

        datos_periodo = prestamo.datos_periodo_actual_cancelacion()

        interes_actual = Decimal('0.00')

        if datos_periodo is not None:
            interes_actual = datos_periodo[3]

        deuda_total = interes + saldo + interes_actual

        if abono < deuda_total:
            return (
                'Para cancelar el préstamo debes pagar '
                'también el interés del período actual'
            )

        if abono > deuda_total:
            return 'El abono supera la deuda total pendiente'

        self.periodo_cancelacion_pendiente = datos_periodo

        interes = prestamo.interes_pendiente() + interes_actual

        self.interes_abonado = interes
        self.capital_abonado = abono - interes

        return self.interes_abonado, self.capital_abonado

        
    def __str__(self):
        return f"{self.prestamo} - {self.valor}"
    

class Recibo(models.Model):
    fecha_recibo = models.DateField(auto_now_add=True)
    abono = models.OneToOneField(Abono,on_delete=models.PROTECT)
    capital_pendiente = models.DecimalField(max_digits=20,decimal_places=2)
    interes_pendiente = models.DecimalField(max_digits=20, decimal_places=2)
    deuda_total_pendiente = models.DecimalField(max_digits=20, decimal_places=2)
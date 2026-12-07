from django import forms
from .models import Prestamo,Deudor,Fiador
from django.utils import timezone
from django.contrib.auth.models import User

class PrestamoForm(forms.ModelForm):
    fecha_prestamo= forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    fecha_vencimiento = forms.DateField(required=False,widget=forms.DateInput(attrs={'type': 'date'})
)
                                    
    class Meta:
        model= Prestamo
        fields= [
            "monto",
            "porcentaje",
            "fecha_prestamo",
            "fecha_vencimiento",
            "modalidad",
            "observaciones",
        ]

    def clean_monto(self):
        monto= self.cleaned_data['monto']
        if monto <= 0:
            raise forms.ValidationError('El monto debe ser mayor a $ 0')
        return monto


    def clean_porcentaje(self):
        porcentaje= self.cleaned_data['porcentaje']
        if porcentaje <= 0 or porcentaje >= 100:
            raise forms.ValidationError("El porcentaje debe estar entre 1 y 99")
        return porcentaje


    def clean_fecha_prestamo(self):
                fecha_prestamo= self.cleaned_data['fecha_prestamo']
                if fecha_prestamo > timezone.now().date():
                    raise forms.ValidationError('La fecha del préstamo no puede ser futura')
                return fecha_prestamo

    def clean(self):
         cleaned_data = super().clean()
         
         modalidad = cleaned_data.get('modalidad')
         fecha_prestamo = cleaned_data.get('fecha_prestamo')
         fecha_vencimiento = cleaned_data.get('fecha_vencimiento')

         if modalidad == Prestamo.Modalidad.modalidad_1:
              
              if not fecha_vencimiento:
                   self.add_error(
                        'fecha_vencimiento',
                         'Debes ingresar la fecha de vencimiento'
                    )
                   
              elif fecha_prestamo and fecha_vencimiento <= fecha_prestamo:
                   self.add_error(
                   'fecha_vencimiento',
                   'La fecha de vencimiento debe ser posterior a la fecha del préstamo'
                   )
                   
         elif modalidad == Prestamo.Modalidad.modalidad_2:
           cleaned_data['fecha_vencimiento'] = None
          
         return cleaned_data


class DeudorForm(forms.ModelForm):
     class Meta:
          model= Deudor 
          fields= [
                "nombre_deudor",
                "cedula",
                "telefono",
                "direccion",
          ]

     def clean_nombre_deudor(self):
          nombre_deudor= self.cleaned_data['nombre_deudor']
          if not nombre_deudor.replace(" ","").isalpha():
               raise forms.ValidationError('Incorrecto el nombre solo debe ser texto')
          return nombre_deudor


     def clean_cedula(self):
          cedula= self.cleaned_data['cedula']
          if not cedula.isdigit():
               raise forms.ValidationError('La cedula debe ser numerica')
          return cedula


     def clean_telefono(self):
          telefono= self.cleaned_data['telefono']
          if not telefono.isdigit():
               raise forms.ValidationError('El telefono solo debe ser numerico')
          return telefono


class FiadorForm(forms.ModelForm):
     class Meta:
          model= Fiador
          fields= [
               'nombre_fiador',
               'cedula_fiador',
               'telefono_fiador',
               'direccion_fiador'
          ]
     
     def __init__(self, *args, **kwargs):
          
          super().__init__(*args, **kwargs)
          
          for campo in self.fields.values():
               campo.required = False
               
          if self.instance and self.instance.pk and self.is_bound:
               datos = self.data.copy()
               
               for nombre_campo in self.fields:
                    if not datos.get(nombre_campo, '').strip():
                         
                         datos[nombre_campo] = getattr(
                              self.instance, nombre_campo
                         )
                         
               self.data = datos


     def clean_nombre_fiador(self):
          nombre_fiador= self.cleaned_data['nombre_fiador']

          if not nombre_fiador.replace(" ","").isalpha():
               raise forms.ValidationError("Incorrecto el nombre del fiador solo debe ser texto")
          return nombre_fiador

     def clean_cedula_fiador(self):
          cedula_fiador= self.cleaned_data['cedula_fiador']
          if not cedula_fiador.isdigit():
               raise forms.ValidationError('la cedula del fiador debe ser numerica')
          return cedula_fiador

     def clean_telefono_fiador(self):
          telefono_fiador= self.cleaned_data['telefono_fiador']
          if not telefono_fiador.isdigit():
               raise forms.ValidationError('el telefono del fiador solo debe ser numerico')
          return telefono_fiador


class RegistroForm(forms.ModelForm):
     password= forms.CharField(widget=forms.PasswordInput)
     password_confirmacion= forms.CharField(widget=forms.PasswordInput)
     
     class Meta:
          model= User
          fields= ['username',
                   'email',
                   'first_name',
                   'last_name']

     def clean(self):
          cleaned_data= super().clean()

          password= cleaned_data.get('password')
          password_confirmacion= cleaned_data.get('password_confirmacion')

          if password and password_confirmacion:
               if password != password_confirmacion:
                    raise forms.ValidationError('Las contraseñas no coinciden')
               
          return cleaned_data

     def clean_username(self):
          username= self.cleaned_data['username']

          if User.objects.filter(username=username).exists():
               raise forms.ValidationError('Ya existe ese nombre de usuario')

          else:
               return username
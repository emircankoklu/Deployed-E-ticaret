from django.db import models

class Settings(models.Model):
    iban = models.CharField(max_length=34, verbose_name='IBAN Adresi')
    first_name = models.CharField(max_length=50, verbose_name='İsim', default='Ad')
    last_name = models.CharField(max_length=50, verbose_name='Soy İsim', default='Soyad')

    def __str__(self):
        return f'{self.first_name} {self.last_name} - Ayarlar'

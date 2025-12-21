from django.db import models

# Create your models here.
class Vid(models.Model):
    vid = models.FileField(upload_to='')
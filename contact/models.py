from django.db import models

class Contact(models.Model):
    name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number=models.CharField(max_length=11)
    question = models.TextField()
    answer = models.TextField(null=True , blank=True)

    def __str__(self):
        return f"{self.name} - {self.last_name} - {self.phone_number}"


# class Cooperation(models.Model):
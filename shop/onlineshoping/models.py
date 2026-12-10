from django.db import models


class users(models.Model):
    firstname = models.CharField(max_length=100)
    lastname = models.CharField(max_length=100)
    mobile = models.CharField(max_length=20, unique=True)
    password = models.CharField(max_length=255)
    date = models.DateField()
    address = models.TextField()

    def __str__(self):
        return f"{self.id} - {self.firstname} {self.lastname} ({self.mobile})"


class products(models.Model):
    productname = models.CharField(max_length=100)
    price = models.IntegerField()
    category = models.CharField(max_length=100)
    quantity = models.IntegerField()
    image = models.ImageField(upload_to='onlineshoping/images')

    def __str__(self):
        return f"{self.id} - {self.productname} (₹{self.price})"


class orders(models.Model):
    customer = models.ForeignKey(users, on_delete=models.CASCADE)
    product = models.ForeignKey(products, on_delete=models.CASCADE)
    day = models.CharField()

    def __str__(self):
        return f"Order {self.id} - {self.customer.firstname}"
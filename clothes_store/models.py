from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User

class Attribute(models.Model):
    name = models.CharField(max_length=100, db_index=True)

    def __str__(self):
        return self.name
    
    class Meta:
        indexes = [models.Index(fields=["name"])]
        verbose_name = "Attribute"
        verbose_name_plural = "Attributes"
        ordering = ["name"]

class AttributeValue(models.Model):
    attribute = models.ForeignKey(Attribute, related_name="values", on_delete=models.CASCADE)
    value = models.CharField(max_length=100, db_index=True)

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"
    
    class Meta:
        indexes = [models.Index(fields=["value"])]
        verbose_name = "Attribute Value"
        verbose_name_plural = "Attribute Values"
        ordering = ["attribute", "value"]

class Charge(models.Model):
    charge_name = models.CharField(max_length=100, db_index=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, validators=[MinValueValidator(0)])

    def __str__(self):
        return f"{self.charge_name} ({self.percentage}%)"
    
    class Meta:
        indexes = [models.Index(fields=["charge_name"])]
        verbose_name = "Charge"
        verbose_name_plural = "Charges"
        ordering = ["charge_name"]

class Product(models.Model):
    product_name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    attributes = models.ManyToManyField(AttributeValue, blank=True, related_name="products")
    charges = models.ManyToManyField(Charge, blank=True, related_name="products")
    total_payable = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    available_qty = models.PositiveIntegerField(default=0, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    

    class Meta:
        db_table = "clothes_store_product"
        indexes = [
            models.Index(fields=["product_name"]),
            models.Index(fields=["available_qty"]),
            models.Index(fields=["created_at"]),
        ]
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ["-created_at"]

    def __str__(self):
        return self.product_name

    def compute_total_payable(self):
        total = self.price
        for c in self.charges.all():
            total += (c.percentage / Decimal("100.00")) * self.price
        return total.quantize(Decimal("0.01"))

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        total = self.compute_total_payable()
        if total != self.total_payable:
            Product.objects.filter(pk=self.pk).update(total_payable=total)
            self.total_payable = total

class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="products/")

    def __str__(self):
        return f"Image for {self.product.product_name}"
    
    class Meta:
        verbose_name = "Product Image"
        verbose_name_plural = "Product Images"
        ordering = ["product"]

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    applied_charges = models.ManyToManyField(Charge, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"Order #{self.id} by {self.user.username}"
    
    class Meta:
        indexes = [models.Index(fields=["created_at"])]
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        ordering = ["-created_at"]

    def calculate_total(self):
        total = Decimal("0.00")
        for item in self.items.all():
            total += item.payable_amount
        self.total_amount = total
        self.save()
        return total

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    payable_amount = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.product.product_name} x {self.qty}"
    
    class Meta:
        indexes = [models.Index(fields=["order", "product"])]
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"
        ordering = ["order", "product"]

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.product.price
        if not self.payable_amount:
            self.payable_amount = (self.unit_price * self.qty).quantize(Decimal("0.01"))
        super().save(*args, **kwargs)

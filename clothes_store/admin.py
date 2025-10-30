from django.contrib import admin
from .models import Attribute, AttributeValue, Charge, Product, ProductImage, Order

admin.site.register(Attribute)
admin.site.register(AttributeValue)
admin.site.register(Charge)
admin.site.register(Product)
admin.site.register(ProductImage)
admin.site.register(Order)

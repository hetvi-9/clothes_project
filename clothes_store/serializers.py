from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from drf_extra_fields.fields import Base64ImageField
from .models import Product, ProductImage, Attribute, AttributeValue, Charge, Order, OrderItem
from django.contrib.auth.models import User

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email"),
            password=validated_data["password"]
        )
        return user

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        user = User(
            username=validated_data["username"],
            email=validated_data.get("email", "")
        )
        user.set_password(validated_data["password"])
        user.save()
        return user


class AttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attribute
        fields = ["id", "name"]

class AttributeValueSerializer(serializers.ModelSerializer):
    attribute = AttributeSerializer(read_only=True)
    class Meta:
        model = AttributeValue
        fields = ["id", "attribute", "value"]

class ChargeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Charge
        fields = ["id", "charge_name", "percentage"]

class ProductImageSerializer(serializers.ModelSerializer):
    image = Base64ImageField(required=False)
    class Meta:
        model = ProductImage
        fields = ["id", "image"]

class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, required=False)
    attributes = AttributeValueSerializer(many=True, read_only=True)
    charges = ChargeSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = ["id", "product_name", "description", "price", "attributes", "charges",
                  "total_payable", "available_qty", "images", "created_at"]
        read_only_fields = ["total_payable", "created_at"]


class OrderItemSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    payable_amount = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ["product", "qty", "unit_price", "payable_amount"]

    def get_payable_amount(self, obj):
        return obj.qty * obj.unit_price

class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user_info = UserSerializer(source="user", read_only=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["id", "user_info", "items", "total_amount", "created_at"]

    def get_total_amount(self, obj):
        return sum([item.payable_amount for item in obj.items.all()])


class OrderCreateSerializer(serializers.ModelSerializer):
    items = serializers.ListField(child=serializers.DictField(), write_only=True)

    class Meta:
        model = Order
        fields = ["items"]

    def create(self, validated_data):
        items_data = validated_data.pop("items")
        user = self.context["request"].user

        with transaction.atomic():
            order = Order.objects.create(user=user)
            total_order_amount = Decimal(0)
            applied_charges_set = set()

            for item in items_data:
                product = Product.objects.get(id=item["product"])
                qty = item["qty"]

                if product.available_qty < qty:
                    raise serializers.ValidationError(f"Not enough stock for {product.product_name}")

                unit_price = product.price
                total_charges = Decimal(0)

                for charge in product.charges.all():
                    amount = (charge.percentage / Decimal(100)) * unit_price * qty
                    total_charges += amount
                    applied_charges_set.add(charge)

                payable_amount = (unit_price * qty + total_charges).quantize(Decimal("0.01"))
                total_order_amount += payable_amount

                product.available_qty -= qty
                product.save()

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    qty=qty,
                    unit_price=unit_price,
                    payable_amount=payable_amount
                )

            for charge in applied_charges_set:
                order.applied_charges.add(charge)

            order.total_amount = total_order_amount
            order.save()

        return order

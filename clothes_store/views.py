from rest_framework import viewsets, status, generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from django.db import transaction
from .models import Product, Order, Attribute, AttributeValue, Charge, OrderItem
from .serializers import (
    ProductSerializer, OrderSerializer, OrderCreateSerializer,
    AttributeSerializer, AttributeValueSerializer,
    ChargeSerializer, RegisterSerializer, UserSerializer
)
from django.http import FileResponse
from rest_framework.decorators import api_view
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from io import BytesIO
import logging

logger = logging.getLogger(__name__)

class SafeModelViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        try:
            return super().list(request, *args, **kwargs)
        except Exception as e:
            logger.exception("Error in list")
            return Response({"error": "Failed to fetch records"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, *args, **kwargs):
        try:
            return super().retrieve(request, *args, **kwargs)
        except Exception as e:
            logger.exception("Error in retrieve")
            return Response({"error": "Record not found"}, status=status.HTTP_404_NOT_FOUND)

    def create(self, request, *args, **kwargs):
        try:
            response = super().create(request, *args, **kwargs)
            return Response({"message": "Record created successfully", "data": response.data}, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.exception("Error in create")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def update(self, request, *args, **kwargs):
        try:
            response = super().update(request, *args, **kwargs)
            return Response({"message": "Record updated successfully", "data": response.data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception("Error in update")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        try:
            response = super().partial_update(request, *args, **kwargs)
            return Response({"message": "Record partially updated successfully", "data": response.data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.exception("Error in partial_update")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        try:
            super().destroy(request, *args, **kwargs)
            return Response({"message": "Record deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            logger.exception("Error in delete")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class ProductViewSet(SafeModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class OrderViewSet(viewsets.GenericViewSet, generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return OrderCreateSerializer
        return OrderSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        output_serializer = OrderSerializer(order)
        
        invoice_url = f"/api/orders/{order.id}/invoice/"
        
        return Response({
            "message": "Order placed successfully!",
            "order": output_serializer.data,
            "invoice_url": invoice_url
        }, status=status.HTTP_201_CREATED)


class AttributeViewSet(SafeModelViewSet):
    queryset = Attribute.objects.all()
    serializer_class = AttributeSerializer

class AttributeValueViewSet(SafeModelViewSet):
    queryset = AttributeValue.objects.all()
    serializer_class = AttributeValueSerializer

class ChargeViewSet(SafeModelViewSet):
    queryset = Charge.objects.all()
    serializer_class = ChargeSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer


def generate_invoice(order):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    
    p.setFont("Helvetica-Bold", 16)
    p.drawString(220, 800, "Invoice")

   
    p.setFont("Helvetica", 12)
    p.drawString(50, 770, f"Order ID: {order.id}")
    p.drawString(50, 750, f"Customer: {order.user.username}")
    p.drawString(50, 730, f"Date: {order.created_at.strftime('%Y-%m-%d')}")

   
    y = 700
    p.drawString(50, y, "Product")
    p.drawString(250, y, "Qty")
    p.drawString(350, y, "Unit Price")
    p.drawString(450, y, "Payable Amount")

   
    y -= 20
    for item in order.items.all():  
        p.drawString(50, y, item.product.product_name)
        p.drawString(250, y, str(item.qty))
        p.drawString(350, y, str(item.unit_price))
        p.drawString(450, y, str(item.payable_amount))
        y -= 20

    
    p.setFont("Helvetica-Bold", 12)
    p.drawString(350, y - 20, "Grand Total:")
    p.drawString(450, y - 20, str(order.total_amount))

    p.showPage()
    p.save()
    buffer.seek(0)
    return buffer

@api_view(["GET"])
def download_invoice(request, order_id):
    try:
        order = Order.objects.get(id=order_id, user=request.user)
        pdf_buffer = generate_invoice(order)
        return FileResponse(pdf_buffer, as_attachment=True, filename=f"invoice_{order_id}.pdf")
    except Order.DoesNotExist:
        return Response({"error": "Order not found"}, status=404)

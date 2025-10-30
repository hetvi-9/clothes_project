import django_filters
from .models import Product, AttributeValue


class ProductFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    attributes = django_filters.ModelMultipleChoiceFilter(field_name="attributes", queryset=AttributeValue.objects.all())
    available = django_filters.BooleanFilter(method="filter_available")

    class Meta:
        model = Product
        fields = ["min_price", "max_price", "attributes", "available"]

    def filter_available(self, queryset, name, value):
        if value:
            return queryset.filter(available_qty__gt=0)
        return queryset

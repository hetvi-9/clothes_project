import openpyxl
from decimal import Decimal
from django.utils import timezone
from clothes_store.models import Product, Attribute, AttributeValue, Charge

def run():
    wb = openpyxl.load_workbook("D:/products.xlsx")
    sheet = wb.active

    total_created = 0
    total_updated = 0
    total_skipped = 0

    print(" Import Started...\n")

    for idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
        try:
            
            (
                product_name,
                description,
                price,
                attribute_text,
                charge_text,
                total_payable,
                available_qty,
                created_at,
                updated_at,
            ) = row

           
            product, created = Product.objects.get_or_create(
                product_name=product_name,
                defaults={
                    "description": description or "",
                    "price": Decimal(price or 0),
                    "total_payable": Decimal(total_payable or 0),
                    "available_qty": int(available_qty or 0),
                    "created_at": timezone.now(),
                    "updated_at": timezone.now(),
                },
            )

            
            if not created:
                product.description = description or ""
                product.price = Decimal(price or 0)
                product.total_payable = Decimal(total_payable or 0)
                product.available_qty = int(available_qty or 0)
                product.updated_at = timezone.now()
                product.save()
                total_updated += 1
            else:
                total_created += 1

          
            attribute_values = []
            if attribute_text:
               
                pairs = [p.strip() for p in attribute_text.split(",")]
                for pair in pairs:
                    if ":" in pair:
                        attr_name, value = [x.strip() for x in pair.split(":", 1)]
                        attribute_obj, _ = Attribute.objects.get_or_create(name=attr_name)
                        attr_value_obj, _ = AttributeValue.objects.get_or_create(
                            attribute=attribute_obj,
                            value=value
                        )
                        attribute_values.append(attr_value_obj)

           
            if attribute_values:
                product.attributes.set(attribute_values)

            
            charge_objs = []
            if charge_text:
               
                charge_items = [c.strip() for c in charge_text.split(",")]
                for c in charge_items:
                    parts = c.split()
                    if len(parts) == 2 and parts[1].endswith("%"):
                        name = parts[0]
                        percent = Decimal(parts[1].replace("%", ""))
                        charge_obj, _ = Charge.objects.get_or_create(
                            charge_name=name,
                            defaults={"percentage": percent}
                        )
                        charge_objs.append(charge_obj)

            
            if charge_objs:
                product.charges.set(charge_objs)

            print(f" Processed Row {idx}: {product_name}")

        except Exception as e:
            print(f" Error at Row {idx}: {e}")
            total_skipped += 1

    print("\n Import Summary")
    print(f"Created: {total_created}")
    print(f"Updated: {total_updated}")
    print(f"Skipped: {total_skipped}")
    print("\n Import process completed successfully!")

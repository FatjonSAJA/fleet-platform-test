from django.contrib import admin

from api.models import Car, Fine, CarDriver, Driver, Certification

# Register your models here.
@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ("make", "model", "year", "license_plate", "fuel_type", "is_available")
    list_filter = ("fuel_type", "transmission", "is_available")
    search_fields = ("make", "model", "license_plate")

@admin.register(Fine)
class Fine(admin.ModelAdmin):
    list_select_related = ("driver", "car")

admin.site.register(CarDriver)
admin.site.register(Driver)
admin.site.register(Certification)
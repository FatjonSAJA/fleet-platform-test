from django.apps import apps
from django.db import models
from django.db.models import Sum, Count, Max, Q, OuterRef, Subquery, Exists


class CarManager(models.Manager):

    def get_available_non_electric_cars(self):
        # using Q and ~Q
        return self.filter(Q(is_available=True) & ~Q(fuel_type='electric'))

    def with_last_driver(self):
        # using Subquery
        car_drivers = apps.get_model("api", "CarDriver")
        last_assignment = car_drivers.objects.filter(
            car=OuterRef('pk')
        ).order_by('-assigned_at')
        return self.annotate(
            last_driver_id=Subquery(last_assignment.values('driver_id')[:1]),
            last_driver_name=Subquery(last_assignment.values('driver__first_name')[:1]),
            last_driver_surname=Subquery(last_assignment.values('driver__last_name')[:1]),
        )

    def with_fines_flag(self):
        # using Exists
        fine = apps.get_model("api", "Fine")
        fines = fine.objects.filter(car=OuterRef('pk'))
        return self.annotate(
            has_fines=Exists(fines)
        )


class FineManager(models.Manager):
    # using aggregate
    def total_fines_amount(self):
        return self.aggregate(total_amount=Sum('amount'))

    def paid_fines_total(self):
        return self.filter(is_paid=True).aggregate(
            total_paid=Sum('amount'),
            count_paid=Count('id')
        )

    def max_fine_per_driver(self):
        # using annotate
        return self.values('driver__id', 'driver__first_name').annotate(
            max_fine=Max('amount')
        )

    def get_max_fine_for_driver(self, driver_name):
        #using annotate
        return self.filter(driver__first_name=driver_name).values(
            'driver__id', 'driver__first_name'
        ).annotate(
            max_fine=Max('amount')
        ).order_by('driver__first_name').first()
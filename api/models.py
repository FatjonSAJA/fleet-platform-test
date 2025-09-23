from autoslug.fields import AutoSlugField
from django.contrib.auth.models import User
from django.db import models
from django.db.models import DateTimeField, ForeignKey, CASCADE
from django.utils import timezone

from api.managers import FineManager, CarManager


# Create your models here.
class BaseModel(models.Model):
    time_created = DateTimeField(auto_now_add=True, blank=True, null=True)
    time_modified = DateTimeField(auto_now=True, blank=True, null=True, db_index=True)
    created_by = ForeignKey(
        User,
        on_delete=CASCADE,
        null=True,
        editable=False,
        related_name="%(class)s_created",
        db_index=False,
    )
    modified_by = ForeignKey(
        User,
        on_delete=CASCADE,
        null=True,
        editable=False,
        related_name="%(class)s_modified",
        db_index=False,
    )

    class Meta:
        abstract = True

    def save(self, force_insert=False, force_update=False, using=None, update_fields=None):
        if update_fields is not None:
            update_fields = {*update_fields, "time_modified"}
        super().save(force_insert=force_insert, force_update=force_update, using=using, update_fields=update_fields)


class Car(BaseModel):
    FUEL_TYPES = [
        ('petrol', 'Petrol'),
        ('diesel', 'Diesel'),
        ('electric', 'Electric'),
        ('hybrid', 'Hybrid'),
    ]

    TRANSMISSION_TYPES = [
        ('manual', 'Manual'),
        ('automatic', 'Automatic'),
    ]

    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    year = models.PositiveIntegerField()
    color = models.CharField(max_length=30)
    license_plate = models.CharField(max_length=20, unique=True)

    fuel_type = models.CharField(max_length=10, choices=FUEL_TYPES)
    transmission = models.CharField(max_length=10, choices=TRANSMISSION_TYPES)
    engine_size = models.DecimalField(max_digits=3, decimal_places=1)
    mileage = models.PositiveIntegerField()

    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_available = models.BooleanField(default=True)

    objects = CarManager()

    @property
    def current_driver(self):
        assignment = self.assignments.filter(unassigned_at__isnull=True).first()
        return assignment.driver if assignment else None

    @property
    def current_assignment(self):
        return self.assignments.filter(unassigned_at__isnull=True).first()

    def __str__(self):
        return f"{self.year} {self.make} {self.model} ({self.license_plate})"


class Driver(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    address = models.TextField()
    license_number = models.CharField(max_length=50, unique=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField()
    is_active = models.BooleanField(default=True)
    certifications = models.ManyToManyField("Certification", related_name="drivers", blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.license_number})"


class CarDriver(models.Model):
    car = models.ForeignKey('Car', on_delete=models.CASCADE, related_name='assignments')
    driver = models.ForeignKey('Driver', on_delete=models.CASCADE, related_name='car_assignments')
    assigned_at = models.DateTimeField(auto_now_add=True)
    unassigned_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-assigned_at']
        indexes = [
            models.Index(fields=["car"], name="index_cardriver_car"),
            models.Index(fields=["driver"], name="index_cardriver_driver"),
        ]
        # relation should be one-one with a condition that unassigned_at be null,
        # so if we have multiple same car with multiple same driver but unassigned_at is not null it is not a problem,
        # but if the same car is related with the same driver and unassigned_at is null,
        # then don't allow to add another relation
        constraints = [
            models.UniqueConstraint(
                fields=["car", "driver"],
                condition=models.Q(unassigned_at__isnull=True),
                name="unique_active_car_driver",
            )
        ]

    def __str__(self):
        return f"{self.driver} → {self.car} ({self.assigned_at})"

    def unassign(self):
        self.unassigned_at = timezone.now()
        self.save()


class Fine(BaseModel):
    VIOLATION_TYPES = [
        ("speeding", "Speeding"),
        ("parking", "Illegal Parking"),
        ("insurance", "No Insurance"),
        ("other", "Other"),
    ]

    violation_type = models.CharField(max_length=20, choices=VIOLATION_TYPES)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    issued_at = models.DateTimeField(default=timezone.now)
    description = models.TextField(blank=True)

    driver = models.ForeignKey("Driver", on_delete=models.CASCADE, related_name="fines")
    car = models.ForeignKey("Car", on_delete=models.CASCADE, related_name="fines")

    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)

    objects = FineManager()

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["driver", "car", "issued_at"],
                name="unique_driver_car_fine",
            )
        ]

    def __str__(self):
        return f"Fine {self.id}: {self.violation_type} for {self.driver} on {self.car}"


class Certification(models.Model):
    """A, A1, B, BE, C1, C1E, C, CE, D1, D1E, D, DE"""
    id = AutoSlugField(primary_key=True, populate_from="name")
    name = models.CharField(max_length=100)
    description = models.TextField(max_length=500)

    def __str__(self):
        return self.name
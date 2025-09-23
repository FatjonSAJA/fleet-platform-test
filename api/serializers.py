from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from api.models import Fine, Car, Driver, CarDriver


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class CarSerializer(serializers.ModelSerializer):
    last_driver_identification = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = Car
        fields = [
            "id",
            "make",
            "model",
            "year",
            "color",
            "license_plate",
            "fuel_type",
            "transmission",
            "engine_size",
            "mileage",
            "price",
            "is_available",
            "time_modified",
            "time_created",
            "last_driver_identification",
        ]

    read_only_fields = ['id', 'time_modified', 'time_created']

    def to_internal_value(self, data):
        # if we send only id then we get the object from db otherwise we keep data sent from user
        if isinstance(data, dict) and "id" in data:
            try:
                return Car.objects.get(id=data["id"])
            except Car.DoesNotExist:
                raise serializers.ValidationError({"id": "Car with this ID does not exist."})
        else:
            return super().to_internal_value(data)

    def get_last_driver_identification(self, obj):
        # will have value if we have these attributes
        # in order to have these attributes we need to override get_queryset in API to include
        # with_last_driver in managers
        name = getattr(obj, 'last_driver_name', None)
        surname = getattr(obj, 'last_driver_surname', None)
        return f"{name} {surname}" if name else None


class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = '__all__'

    def to_internal_value(self, data):
        if isinstance(data, dict) and "id" in data:
            try:
                return Driver.objects.get(id=data["id"])
            except Driver.DoesNotExist:
                raise serializers.ValidationError({"id": "Driver with this ID does not exist."})
        else:
            return super().to_internal_value(data)

class CarDriverSerializer(serializers.ModelSerializer):
    car_plate = serializers.CharField(source="car.license_plate", read_only=True)
    driver_name = serializers.SerializerMethodField(read_only=True)
    notes = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = CarDriver
        fields = [
            "id",
            "car",
            "driver",
            "assigned_at",
            "unassigned_at",
            "notes",
            "car_plate",
            "driver_name",
        ]
        read_only_fields = ['id']

    def get_driver_name(self, car_driver):
        return f"{car_driver.driver.first_name} {car_driver.driver.last_name}" \
            if car_driver.driver else None

    def validate_notes(self, value):
        if len(value) > 500:
            raise serializers.ValidationError("Notes cannot exceed 500 characters.")
        return value

    def validate(self, attrs):
        assigned_at = attrs.get("assigned_at", getattr(self.instance, "assigned_at", None))
        unassigned_at = attrs.get("unassigned_at", getattr(self.instance, "unassigned_at", None))

        if assigned_at and unassigned_at and unassigned_at < assigned_at:
            raise serializers.ValidationError("Unassigned date cannot be before assigned date.")


class FineSerializer(serializers.ModelSerializer):
    car = CarSerializer(required=False)
    driver = DriverSerializer(required=False)

    class Meta:
        model = Fine
        fields = [
            "id",
            "violation_type",
            "amount",
            "issued_at",
            "description",
            "driver",
            "car",
            "is_paid",
            "paid_at",
        ]

    @transaction.atomic
    def create(self, validated_data):
        car_data = validated_data.pop("car", None)
        driver_data = validated_data.pop("driver", None)

        if isinstance(car_data, Car):
            car = car_data
        else:
            car =Car.objects.create(**car_data)

        if isinstance(driver_data, Driver):
            driver = driver_data
        else:
            driver =Driver.objects.create(**driver_data)

        validated_data['car'] = car
        validated_data['driver'] = driver
        return super().create(validated_data)


    def update(self, instance, validated_data):
        car_data = validated_data.pop("car", None)
        driver_data = validated_data.pop("driver", None)

        with transaction.atomic():
            if isinstance(car_data, Car):
                instance.car = car_data
            else:
                instance.car = Car.objects.create(**car_data)

            if isinstance(driver_data, Driver):
                instance.driver = driver_data
            else:
                instance.driver = Driver.objects.create(**driver_data)

            return super().update(instance, validated_data)
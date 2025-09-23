import django_filters as df


class UserFilter(df.FilterSet):
    name = df.CharFilter(field_name="username", lookup_expr="istartswith")

class CarDriverFilter(df.FilterSet):
    assigned_at__gte = df.DateFilter(field_name="assigned_at", lookup_expr="gte")
    assigned_at__lte = df.DateFilter(field_name="assigned_at", lookup_expr="lte")
    car_plate = df.CharFilter(field_name="car__license_plate", lookup_expr="icontains")

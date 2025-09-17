import django_filters as df


class UserFilter(df.FilterSet):
    name = df.CharFilter(field_name="username", lookup_expr="istartswith")
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.db.models import Prefetch, Q
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, viewsets, views, filters
from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.decorators import api_view, action, renderer_classes, throttle_classes
from rest_framework.parsers import FileUploadParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import StaticHTMLRenderer
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from api.filters import UserFilter, CarDriverFilter
from api.models import Car, CarDriver, Fine
from api.permissions import IsOwnerOrReadOnly
from api.serializers import UserSerializer, CarSerializer, CarDriverSerializer, FineSerializer


class TenPerMinuteThrottle(UserRateThrottle):
    scope = 'ten_per_minute'
# Create your views here.
@api_view(["GET"])
@throttle_classes([TenPerMinuteThrottle])
def hello_world(request):
    return Response({"message": "Hello, World!"})

# class UserDetailView(generics.RetrieveAPIView):
#     queryset = User.objects.all()
#     serializer_class = UserSerializer
#     lookup_field = 'username'
#     lookup_url_kwarg = 'user_name'

class UserListView(generics.ListAPIView):
    # permission_classes = [IsAuthenticated]
    queryset = User.objects.all()
    serializer_class = UserSerializer
    # filter_backends = [filters.SearchFilter]
    # search_fields = ['username', 'email']

class LoginView(APIView):
    authentication_classes = [BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "message": f"Hello {request.user.username}, you are logged in!"
        })

class LogoutView(APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"message": "Successfully logged out."})



# class UserViewSet(viewsets.ReadOnlyModelViewSet):
#     """
#     A viewset that provides the standard actions
#     """
#     queryset = User.objects.all()
#     serializer_class = UserSerializer
#     lookup_field = 'username'
#
#     @action(detail=True)
#     def group_names(self, request, pk=None):
#         user = self.get_object()
#         groups = user.groups.all()
#         return Response([group.name for group in groups])

# views.py
class FileUploadView(views.APIView):
    parser_classes = [FileUploadParser]

    def put(self, request, filename, format=None):
        file_obj = request.data['file']

        return Response(status=204)

@api_view(['GET'])
@renderer_classes([StaticHTMLRenderer])
def simple_html_view(request):
    data = '<html><body><h1>Hello, world</h1></body></html>'
    return Response(data)

@throttle_classes([TenPerMinuteThrottle])
class ReadOnlyCarViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CarSerializer
    lookup_field = "license_plate"

    def get_queryset(self):
        return Car.objects.with_last_driver().defer("price", "mileage")

class ReadOnlyCarDriverViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        CarDriver.objects
        .select_related('car', 'driver')
        .only('id', 'car', 'driver', 'assigned_at', 'unassigned_at')
        .prefetch_related(
            Prefetch('car__assignments'),
        )
    )
    serializer_class = CarDriverSerializer
    lookup_field = 'lookup_value' #we can use firstname or last name or license plate

    def get_object(self):
        lookup_value = self.kwargs[self.lookup_field]
        queryset = self.filter_queryset(self.get_queryset())

        obj = get_object_or_404(
            queryset,
            Q(driver__first_name__icontains=lookup_value) |
            Q(driver__last_name__icontains=lookup_value) |
            Q(car__license_plate__iexact=lookup_value)
        )
        return obj

class FineViewSet(viewsets.ModelViewSet):
    queryset = Fine.objects.all()
    serializer_class = FineSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            modified_by=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(
            modified_by=self.request.user
        )

class CarDriverViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CarDriver.objects.select_related("car", "driver").all()
    serializer_class = CarDriverSerializer

    filterset_class = CarDriverFilter
    search_fields = ["car__license_plate", "driver__first_name", "driver__last_name"]
    ordering_fields = ["assigned_at", "unassigned_at", "car__license_plate"]
    ordering = ["-assigned_at"]

    @action(detail=False, methods=["get"], url_path="active")
    def active_assignments(self, request):
        active_qs = self.queryset.filter(unassigned_at__isnull=True)
        page = self.paginate_queryset(active_qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(active_qs, many=True)
        return Response(serializer.data)


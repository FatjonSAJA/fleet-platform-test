from django.urls import path, re_path

from .utils import CustomReadOnlyRouter
from .views import hello_world, \
    simple_html_view, UserListView, \
    FileUploadView, LoginView, \
    LogoutView  # , UserDetailView, UserListView, UserViewSet, FileUploadView, simple_html_view

# router = CustomReadOnlyRouter()
# router.register('users', UserViewSet)
# urlpatterns = router.urls

urlpatterns = [
    path('hello/', hello_world),
    path('hello-html/', simple_html_view),
    # path('users/<str:user_name>/', UserDetailView.as_view()),
    path('users/list/', UserListView.as_view()),
    path('login/bauth', LoginView.as_view()),
path('logout/bauth', LogoutView.as_view(), name='logout'),
    re_path(r'^upload/(?P<filename>[^/]+)$', FileUploadView.as_view())
]
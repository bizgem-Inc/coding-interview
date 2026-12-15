from django.urls import path

from api.views.category import CategoryListCreateAPIView, CategoryRetrieveUpdateDestroyAPIView

urlpatterns = [
    path("categories/", CategoryListCreateAPIView.as_view(), name="category-list-create"),
    path("categories/<uuid:pk>/", CategoryRetrieveUpdateDestroyAPIView.as_view(), name="category-detail"),
]

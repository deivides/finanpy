from django.urls import path

from .views import (
    TransferCreateView,
    TransferDeleteView,
    TransferListView,
    TransferUpdateView,
)

urlpatterns = [
    path('', TransferListView.as_view(), name='transfer_list'),
    path('new/', TransferCreateView.as_view(), name='transfer_create'),
    path(
        '<int:pk>/edit/',
        TransferUpdateView.as_view(),
        name='transfer_update',
    ),
    path(
        '<int:pk>/delete/',
        TransferDeleteView.as_view(),
        name='transfer_delete',
    ),
]

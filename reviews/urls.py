from django.urls import path

from .views import ReviewDeleteView, ReviewPromptUpdateView, ReviewView

urlpatterns = [
    path('review/', ReviewView.as_view(), name='review'),
    path('review/delete/', ReviewDeleteView.as_view(), name='review_delete'),
    path(
        'review/prompt/',
        ReviewPromptUpdateView.as_view(),
        name='review_prompt_update',
    ),
]

"""Send the production landing page to the Africa application, retaining APIs."""
from django.urls import path
from django.views.generic.base import RedirectView
from .urls import urlpatterns as application_patterns

urlpatterns = [path('', RedirectView.as_view(url='/demo/', permanent=False))]
urlpatterns += [pattern for pattern in application_patterns if str(pattern.pattern) != '']

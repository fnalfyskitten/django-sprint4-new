from django.views.generic import DetailView, UpdateView
from django.contrib.auth.models import User
from django.contrib.auth.mixins import LoginRequiredMixin


class UserProfileView(DetailView):
    model = User
    template_name = 'profile.html'
    slug_url_kwarg = 'username'
    context_object_name = 'profile_user'


class EditProfileView(LoginRequiredMixin, UpdateView):
    model = User
    fields = ['first_name', 'last_name', ]

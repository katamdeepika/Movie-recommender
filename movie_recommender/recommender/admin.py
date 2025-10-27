from django.contrib import admin
from .models import User
from .models import Favourite
# Register User model to see it in admin
admin.site.register(User)
admin.site.register(Favourite)  # Register Favourite model as well

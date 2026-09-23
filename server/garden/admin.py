from django.contrib import admin

from garden.models import Amendment, Disease, Rose


admin.site.register((Rose, Amendment, Disease))

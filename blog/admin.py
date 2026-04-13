from django.contrib import admin
from .models import *

# Register your models here.
admin.site.register(User)
admin.site.register(Task)
admin.site.register(Submission)
admin.site.register(Notification)
admin.site.register(Question)
@admin.register(TestFile)
class TestFileAdmin(admin.ModelAdmin):
    list_display = ("id", "teacher", "file", "level", "created_at")
    list_filter = ("level", "created_at", "teacher")
    search_fields = ("teacher__username", "file")
    ordering = ("-created_at",)

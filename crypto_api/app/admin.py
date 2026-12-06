"""Allow-list project models exposed in the LenAPI admin console.

Register only models that administrators should be able to view or manage.
When this file has no registrations, the console exposes no application models.
"""

from lenapi.admin import admin

# Example:
# from .models import Student
#
# admin.register(
#     Student,
#     fields=("person_name", "course"),
#     readonly=("course",),
#     exclude=("password", "private_notes"),
# )

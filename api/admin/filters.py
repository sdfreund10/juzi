from django.contrib import admin

ARCHIVED_YES = "yes"


class FlagStatusFilter(admin.SimpleListFilter):
    title = "flag status"
    parameter_name = "flag_status"

    def lookups(self, request, model_admin):
        return (
            ("flagged", "Flagged"),
            ("unflagged", "Unflagged"),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "flagged":
            return queryset.filter(flagged_by__isnull=False)
        if value == "unflagged":
            return queryset.filter(flagged_by__isnull=True)
        return queryset


class ArchiveStatusFilter(admin.SimpleListFilter):
    """Shows active words by default, replacing the stock "All" choice with "Active"."""

    title = "archive status"
    parameter_name = "archived"

    def lookups(self, request, model_admin):
        return ((ARCHIVED_YES, "Archived"),)

    def queryset(self, request, queryset):
        if self.value() == ARCHIVED_YES:
            return queryset.filter(archived_at__isnull=False)
        return queryset.active()

    def choices(self, changelist):
        yield {
            "selected": self.value() is None,
            "query_string": changelist.get_query_string(remove=[self.parameter_name]),
            "display": "Active",
        }
        yield {
            "selected": self.value() == ARCHIVED_YES,
            "query_string": changelist.get_query_string({self.parameter_name: ARCHIVED_YES}),
            "display": "Archived",
        }

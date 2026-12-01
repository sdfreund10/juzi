from django.contrib import admin

from api.models import Learner, LearnerScore, UserWord


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    list_display = ("user", "proficiency_level")
    list_select_related = ("user",)
    list_filter = ("proficiency_level",)
    autocomplete_fields = ("user",)
    search_fields = ("user__username", "user__email")


@admin.register(LearnerScore)
class LearnerScoreAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "starting_score", "score")
    list_select_related = ("user",)
    list_filter = ("date",)
    autocomplete_fields = ("user",)
    search_fields = ("user__username", "user__email")
    ordering = ("-date",)


@admin.register(UserWord)
class UserWordAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "word",
        "easy_streak",
        "easy_count",
        "due_on",
        "last_practiced_at",
    )
    list_select_related = ("user", "word")
    autocomplete_fields = ("user", "word")
    search_fields = (
        "word__chinese",
        "word__pinyin",
        "word__english_basic",
        "user__username",
        "user__email",
    )

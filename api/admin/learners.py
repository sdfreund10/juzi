from django.contrib import admin

from api.models import Learner, LearnerScore, UserWord

USER_FIELD = "user"
USER_USERNAME = "user__username"
USER_EMAIL = "user__email"


@admin.register(Learner)
class LearnerAdmin(admin.ModelAdmin):
    list_display = (USER_FIELD, "proficiency_level")
    list_select_related = (USER_FIELD,)
    list_filter = ("proficiency_level",)
    autocomplete_fields = (USER_FIELD,)
    search_fields = (USER_USERNAME, USER_EMAIL)


@admin.register(LearnerScore)
class LearnerScoreAdmin(admin.ModelAdmin):
    list_display = (USER_FIELD, "date", "starting_score", "score")
    list_select_related = (USER_FIELD,)
    list_filter = ("date",)
    autocomplete_fields = (USER_FIELD,)
    search_fields = (USER_USERNAME, USER_EMAIL)
    ordering = ("-date",)


@admin.register(UserWord)
class UserWordAdmin(admin.ModelAdmin):
    list_display = (
        USER_FIELD,
        "word",
        "easy_streak",
        "easy_count",
        "due_on",
        "last_practiced_at",
    )
    list_select_related = (USER_FIELD, "word")
    autocomplete_fields = (USER_FIELD, "word")
    search_fields = (
        "word__chinese",
        "word__pinyin",
        "word__english_basic",
        USER_USERNAME,
        USER_EMAIL,
    )

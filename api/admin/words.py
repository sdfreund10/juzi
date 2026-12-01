from types import MappingProxyType

from django.contrib import admin, messages
from django.utils import timezone
from django.utils.text import capfirst

from api.admin.filters import ArchiveStatusFilter, FlagStatusFilter
from api.models import Word
from api.services.card_review import SUGGESTION_FIELDS, CardReviewFailed, review_card
from api.services.embeddings import EmbeddingFailed, refresh_word_embedding

VERDICT_LABELS = MappingProxyType(
    {
        "no_clear_issue": "No clear issue",
        "issues_found": "Issues found",
        "remove": "Remove card",
        "needs_human_review": "Needs human review",
    }
)
CHINESE = "chinese"
FLAGGED_BY = "flagged_by"
FIELDSET_FIELDS = "fields"


def card_review_context(word: Word) -> dict:
    try:
        review = review_card(word)
    except CardReviewFailed as exc:
        return {"error": str(exc)}
    return {
        "verdict": VERDICT_LABELS[review["verdict"]],
        "recommends_removal": review["verdict"] == "remove",
        "findings": review["findings"],
        "suggestions": [
            (capfirst(Word._meta.get_field(name).verbose_name), review["suggestions"][name])
            for name in SUGGESTION_FIELDS
        ],
    }


@admin.register(Word)
class WordAdmin(admin.ModelAdmin):
    list_display = (
        CHINESE,
        "pinyin",
        "english_basic",
        "hsk_level",
        FLAGGED_BY,
        "flag_reason",
    )
    list_display_links = (CHINESE,)
    list_filter = (ArchiveStatusFilter, FlagStatusFilter, FLAGGED_BY)
    list_select_related = (FLAGGED_BY,)
    search_fields = (CHINESE, "simplified", "pinyin", "english_basic")
    readonly_fields = ("reporter", "reason", "archived_at")

    # WPS431 nested class: Django admin loads CSS via a nested Media class.
    class Media:  # noqa: WPS431
        css = {"all": ("admin/css/card_review.css",)}

    fieldsets = (
        (
            "Vocabulary",
            {
                FIELDSET_FIELDS: (
                    CHINESE,
                    "simplified",
                    "pinyin",
                    "english_basic",
                    "hsk_level",
                ),
            },
        ),
        (
            "Example",
            {
                FIELDSET_FIELDS: (
                    "example_sentence_traditional",
                    "example_sentence_simplified",
                    "example_sentence_pinyin",
                    "example_sentence_english",
                ),
            },
        ),
        (
            "Review",
            {
                FIELDSET_FIELDS: ("reporter", "reason", "archived_at"),
            },
        ),
    )

    @admin.display(description="Reporter")
    def reporter(self, obj: Word) -> str:
        if obj.flagged_by_id is None:
            return "—"
        return str(obj.flagged_by)

    @admin.display(description="Reason")
    def reason(self, obj: Word) -> str:
        if not obj.flag_reason:
            return "—"
        return obj.get_flag_reason_display()

    def has_delete_permission(self, request, obj=None):
        return False

    # WPS211 too many arguments: Django's stock ModelAdmin.render_change_form
    # signature requires these parameters; we cannot shrink the arity.
    def render_change_form(  # noqa: WPS211
        self,
        request,
        context,
        add=False,
        change=False,
        form_url="",
        obj=None,
    ):
        if obj and self.has_change_permission(request, obj):
            query = request.GET.copy()
            query["include_analysis"] = "true"
            context["analyze_url"] = f"?{query.urlencode()}"
            if request.method == "GET" and "include_analysis" in request.GET:
                context["card_review"] = card_review_context(obj)
        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        if change and "_save_and_unflag" in request.POST:
            obj.flagged_by = None
            obj.flag_reason = ""
        if change and "_save_and_archive" in request.POST:
            obj.archived_at = timezone.now()
        if change and "_save_and_restore" in request.POST:
            obj.archived_at = None
        super().save_model(request, obj, form, change)
        try:
            refresh_word_embedding(obj)
        except EmbeddingFailed:
            self.message_user(
                request,
                "The word was saved and the embedding was not updated.",
                messages.WARNING,
            )

    def construct_change_message(self, request, form, formsets, add=False):
        change_message = super().construct_change_message(request, form, formsets, add)
        if add:
            return change_message
        fields = []
        if "_save_and_unflag" in request.POST:
            fields.extend([FLAGGED_BY, "flag_reason"])
        if "_save_and_archive" in request.POST or "_save_and_restore" in request.POST:
            fields.append("archived_at")
        if fields:
            change_message = [*change_message, {"changed": {FIELDSET_FIELDS: fields}}]
        return change_message

    def response_change(self, request, obj):
        if "_save_and_unflag" in request.POST:
            self.message_user(request, "Saved and unflagged.", messages.SUCCESS)
        if "_save_and_archive" in request.POST:
            self.message_user(request, "Saved and archived.", messages.SUCCESS)
        if "_save_and_restore" in request.POST:
            self.message_user(request, "Saved and restored.", messages.SUCCESS)
        return super().response_change(request, obj)

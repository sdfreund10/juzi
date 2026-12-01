from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from api.models import Category, UserWord, Word
from api.serializers import (
    BuildDeckSerializer,
    CreateSessionSerializer,
    DeckCompletionSerializer,
    FlagWordSerializer,
    LearnerScoreQuerySerializer,
    RateCardSerializer,
    UndoRatingSerializer,
)
from api.services.categories import list_topic_categories
from api.services.deck.service import DeckUnavailable, NoMatchingWords, create_deck
from api.services.learner_score import (
    DEFAULT_SERIES_DAYS,
    LearnerScoreSnapshot,
    get_learner_score,
    record_completion,
)
from api.services.scheduling import (
    RatingNotUndoableError,
    UserWordNotFoundError,
    rate_user_word,
    undo_rating,
)
from api.services.sessions import EmptySessionError, StudySession, build_session


def _category_list_payload(category: Category) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "novice_count": category.novice_count,
        "intermediate_count": category.intermediate_count,
        "advanced_count": category.advanced_count,
        "expert_count": category.expert_count,
        "last_practiced_at": (
            category.last_practiced_at.isoformat() if category.last_practiced_at else None
        ),
        "public": category.owner_id is None,
    }


def _session_payload(session: StudySession) -> dict:
    return {
        "category": {
            "id": session.category.id,
            "name": session.category.name,
        },
        "difficulties": session.difficulties,
        "total": session.total,
        "cards": [
            {
                "word_id": card.word_id,
                "mode": card.mode,
                "answer_chinese": card.answer_chinese,
                "answer_pinyin": card.answer_pinyin,
                "answer_english": card.answer_english,
                "example_chinese": card.example_chinese,
                "example_pinyin": card.example_pinyin,
                "example_english": card.example_english,
                "progress": {
                    "easy_streak": card.easy_streak,
                    "easy_count": card.easy_count,
                    "due_on": card.due_on.isoformat() if card.due_on else None,
                    "last_practiced_at": (
                        card.last_practiced_at.isoformat() if card.last_practiced_at else None
                    ),
                },
            }
            for card in session.cards
        ],
    }


def _user_word_payload(user_word: UserWord) -> dict:
    return {
        "user_word": {
            "id": user_word.id,
            "word_id": user_word.word_id,
            "easy_streak": user_word.easy_streak,
            "easy_count": user_word.easy_count,
            "due_on": user_word.due_on.isoformat() if user_word.due_on else None,
            "last_practiced_at": (
                user_word.last_practiced_at.isoformat() if user_word.last_practiced_at else None
            ),
        },
    }


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def build_deck(request: Request) -> Response:
    serializer = BuildDeckSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        category = create_deck(
            user=request.user,
            prompt=serializer.validated_data["prompt"],
            size=serializer.validated_data["size"],
        )
    except DeckUnavailable:
        return Response(
            {"detail": "Could not build a deck. Try again."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except NoMatchingWords:
        return Response(
            {"detail": "No matching words."},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    return Response(
        {"id": category.id, "name": category.name},
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def categories(request: Request) -> Response:
    return Response(
        [_category_list_payload(category) for category in list_topic_categories(user=request.user)]
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_session(request: Request) -> Response:
    serializer = CreateSessionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    category_id = serializer.validated_data["category_id"]
    difficulties = serializer.validated_data["difficulties"]

    try:
        category = Category.objects.get(pk=category_id)
    except Category.DoesNotExist:
        return Response(
            {"detail": "Category not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    if category.owner_id is not None and category.owner_id != request.user.id:
        return Response(
            {"detail": "Category not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        session = build_session(
            user=request.user,
            category=category,
            difficulties=difficulties,
        )
    except EmptySessionError:
        return Response(
            {"detail": "No cards match."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(_session_payload(session), status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def rate_card(request: Request) -> Response:
    # TODO: add custom Sentry tracing once available; this path must stay fast.
    serializer = RateCardSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        result = rate_user_word(
            user=request.user,
            word_id=serializer.validated_data["word_id"],
            grade=serializer.validated_data["grade"],
            last_practiced_at=serializer.validated_data["last_practiced_at"],
        )
    except UserWordNotFoundError:
        return Response(
            {"detail": "Word progress not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        _user_word_payload(result),
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def undo_card_rating(request: Request) -> Response:
    # Trusts client `previous`; see undo_rating docstring for the known race.
    serializer = UndoRatingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        undo_rating(user=request.user, **serializer.validated_data)
    except UserWordNotFoundError:
        return Response({"detail": "Word progress not found."}, status=status.HTTP_404_NOT_FOUND)
    except RatingNotUndoableError:
        return Response(
            {"detail": "A newer rating was saved."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def flag_word(request: Request) -> Response:
    serializer = FlagWordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        word = Word.objects.get(pk=serializer.validated_data["word_id"])
    except Word.DoesNotExist:
        return Response(
            {"detail": "Word not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if word.flagged_by_id is None:
        word.flagged_by = request.user
        word.flag_reason = serializer.validated_data["reason"]
        word.save(update_fields=["flagged_by", "flag_reason"])

    return Response({}, status=status.HTTP_200_OK)


def _learner_score_payload(snapshot: LearnerScoreSnapshot) -> dict:
    return {
        "score": float(snapshot.score),
        "days": [
            {"date": point.date.isoformat(), "score": float(point.score)} for point in snapshot.days
        ],
    }


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def learner_score(request: Request) -> Response:
    query = LearnerScoreQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    days = query.validated_data.get("days", DEFAULT_SERIES_DAYS)
    snapshot = get_learner_score(user=request.user, days=days)
    return Response(_learner_score_payload(snapshot))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def record_deck_completion(request: Request) -> Response:
    serializer = DeckCompletionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = record_completion(
        user=request.user,
        difficulties=serializer.validated_data["difficulties"],
        client_id=serializer.validated_data["client_id"],
    )
    row = result.row
    return Response(
        {
            "date": row.date.isoformat(),
            "starting_score": float(row.starting_score),
            "score": float(row.score),
            "points": float(result.points),
            "client_id": result.client_id,
        },
        status=status.HTTP_200_OK,
    )

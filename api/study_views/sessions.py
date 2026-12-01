from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from api.models import Category, Word
from api.serializers import (
    CreateSessionSerializer,
    FlagWordSerializer,
    RateCardSerializer,
    UndoRatingSerializer,
)
from api.services.scheduling import (
    RatingNotUndoableError,
    UserWordNotFoundError,
    rate_user_word,
    undo_rating,
)
from api.services.sessions import EmptySessionError, build_session
from api.study_views.payloads import session_payload, user_word_payload

HTTP_POST = "POST"
DETAIL_KEY = "detail"


@api_view([HTTP_POST])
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
            {DETAIL_KEY: "Category not found."},
            status=status.HTTP_404_NOT_FOUND,
        )
    if category.owner_id is not None and category.owner_id != request.user.id:
        return Response(
            {DETAIL_KEY: "Category not found."},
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
            {DETAIL_KEY: "No cards match."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(session_payload(session), status=status.HTTP_200_OK)


@api_view([HTTP_POST])
@permission_classes([IsAuthenticated])
def rate_card(request: Request) -> Response:
    # TODO: add custom Sentry tracing once available; this path must stay fast.
    serializer = RateCardSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        user_word = rate_user_word(
            user=request.user,
            word_id=serializer.validated_data["word_id"],
            grade=serializer.validated_data["grade"],
            last_practiced_at=serializer.validated_data["last_practiced_at"],
        )
    except UserWordNotFoundError:
        return Response(
            {DETAIL_KEY: "Word progress not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(
        user_word_payload(user_word),
        status=status.HTTP_200_OK,
    )


@api_view([HTTP_POST])
@permission_classes([IsAuthenticated])
def undo_card_rating(request: Request) -> Response:
    # Trusts client `previous`; see undo_rating docstring for the known race.
    serializer = UndoRatingSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        undo_rating(user=request.user, **serializer.validated_data)
    except UserWordNotFoundError:
        return Response({DETAIL_KEY: "Word progress not found."}, status=status.HTTP_404_NOT_FOUND)
    except RatingNotUndoableError:
        return Response(
            {DETAIL_KEY: "A newer rating was saved."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view([HTTP_POST])
@permission_classes([IsAuthenticated])
def flag_word(request: Request) -> Response:
    serializer = FlagWordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        word = Word.objects.get(pk=serializer.validated_data["word_id"])
    except Word.DoesNotExist:
        return Response(
            {DETAIL_KEY: "Word not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    if word.flagged_by_id is None:
        word.flagged_by = request.user
        word.flag_reason = serializer.validated_data["reason"]
        word.save(update_fields=["flagged_by", "flag_reason"])

    return Response({}, status=status.HTTP_200_OK)

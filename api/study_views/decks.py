from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers import BuildDeckSerializer
from api.services.categories import list_topic_categories
from api.services.deck.service import DeckUnavailable, NoMatchingWords, create_deck
from api.study_views.payloads import category_list_payload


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
        [category_list_payload(category) for category in list_topic_categories(user=request.user)]
    )

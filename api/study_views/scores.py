from __future__ import annotations

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from api.serializers import DeckCompletionSerializer, LearnerScoreQuerySerializer
from api.services.learner_score import (
    DEFAULT_SERIES_DAYS,
    get_learner_score,
    record_completion,
)
from api.study_views.payloads import learner_score_payload


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def learner_score(request: Request) -> Response:
    query = LearnerScoreQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    days = query.validated_data.get("days", DEFAULT_SERIES_DAYS)
    snapshot = get_learner_score(user=request.user, days=days)
    return Response(learner_score_payload(snapshot))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def record_deck_completion(request: Request) -> Response:
    serializer = DeckCompletionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    completion = record_completion(
        user=request.user,
        difficulties=serializer.validated_data["difficulties"],
        client_id=serializer.validated_data["client_id"],
    )
    row = completion.row
    return Response(
        {
            "date": row.date.isoformat(),
            "starting_score": float(row.starting_score),
            "score": float(row.score),
            "points": float(completion.points),
            "client_id": completion.client_id,
        },
        status=status.HTTP_200_OK,
    )

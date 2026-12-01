"""Request serializers for auth and study endpoints."""

from api.serializers.auth import LoginSerializer as LoginSerializer
from api.serializers.auth import ProficiencyLevelSerializer as ProficiencyLevelSerializer
from api.serializers.deck import BuildDeckSerializer as BuildDeckSerializer
from api.serializers.deck import DeckCompletionSerializer as DeckCompletionSerializer
from api.serializers.deck import LearnerScoreQuerySerializer as LearnerScoreQuerySerializer
from api.serializers.study import CreateSessionSerializer as CreateSessionSerializer
from api.serializers.study import FlagWordSerializer as FlagWordSerializer
from api.serializers.study import RateCardSerializer as RateCardSerializer
from api.serializers.study import UndoRatingSerializer as UndoRatingSerializer
from api.serializers.study import UserWordProgressSerializer as UserWordProgressSerializer

"""`Me` (contracts/api.md §3; data-model.md §2; docs/13-api.md §7.1)."""

from typing import Any

from allauth.mfa.models import Authenticator
from allauth.mfa.utils import is_mfa_enabled
from rest_framework import serializers

from accounts.choices import EditorFont, PageWidth
from accounts.models import User


class EditorPrefsSerializer(serializers.Serializer[dict[str, Any]]):
    """The documented shape of `User.editor_prefs` (data-model.md §2, Doc issue D8)."""

    font = serializers.ChoiceField(choices=EditorFont.choices)
    font_size = serializers.IntegerField(min_value=14, max_value=28)
    line_height = serializers.FloatField(min_value=1.5, max_value=2.2)
    page_width = serializers.ChoiceField(choices=PageWidth.choices)
    typewriter_scroll = serializers.BooleanField()


class MeSerializer(serializers.ModelSerializer[User]):
    """The signed-in user. `mfa_enabled` is computed from allauth: false means the web app must
    send the user to two-step setup (spec FR-003; research R5)."""

    editor_prefs = EditorPrefsSerializer(read_only=True)
    mfa_enabled = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "display_name",
            "timezone",
            "preferred_theme",
            "editor_prefs",
            "mfa_enabled",
        ]
        read_only_fields = fields

    def get_mfa_enabled(self, user: User) -> bool:
        return bool(is_mfa_enabled(user, [Authenticator.Type.TOTP]))

from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from api.models.category import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "company", "name", "parent_category", "created_at", "updated_at"]
        # DRF 3.14 は Meta.constraints の UniqueConstraint を自動検証しないため明示する
        # （未指定だと重複登録が IntegrityError になり 500 が返る）
        validators = [
            UniqueTogetherValidator(queryset=Category.objects.all(), fields=["company", "name"]),
        ]

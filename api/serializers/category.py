from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from api.models.category import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "company", "name", "parent_category", "created_at", "updated_at"]
        validators = [
            UniqueTogetherValidator(queryset=Category.objects.all(), fields=["company", "name"]),
        ]

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        parent = attrs.get("parent_category", getattr(self.instance, "parent_category", None))

        if parent is not None and parent.company != company:
            raise serializers.ValidationError({"parent_category": "同じ企業のカテゴリを指定してください。"})

        while parent is not None:
            if parent == self.instance:
                raise serializers.ValidationError({"parent_category": "自分自身や子孫は指定できません。"})
            parent = parent.parent_category

        return attrs

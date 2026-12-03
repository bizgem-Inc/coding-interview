from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from api.models.category import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "company", "name", "parent_category", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
        # DRF 3.14 は UniqueConstraint からバリデータを生成しないため明示する（無いと重複時に 500 になる）
        validators = [
            UniqueTogetherValidator(
                queryset=Category.objects.all(),
                fields=["company", "name"],
                message="同じ企業内に同名のカテゴリが既に存在します。",
            )
        ]

    def validate(self, attrs):
        instance = self.instance
        company = attrs.get("company", instance.company if instance else None)
        parent_category = attrs.get("parent_category", instance.parent_category if instance else None)

        # 付け替えると子カテゴリとの親子関係が企業をまたぐため、変更不可とする
        if instance is not None and "company" in attrs and attrs["company"] != instance.company:
            raise serializers.ValidationError({"company": "企業は変更できません。"})

        if parent_category is not None:
            if parent_category.company_id != company.pk:
                raise serializers.ValidationError({"parent_category": "親カテゴリには同じ企業のカテゴリを指定してください。"})
            if instance is not None and self._is_self_or_descendant(parent_category, instance):
                raise serializers.ValidationError({"parent_category": "自身または子孫のカテゴリを親カテゴリに指定することはできません。"})

        return attrs

    @staticmethod
    def _is_self_or_descendant(candidate, category):
        visited = set()
        node = candidate
        while node is not None and node.pk not in visited:
            if node.pk == category.pk:
                return True
            visited.add(node.pk)
            node = node.parent_category
        return False

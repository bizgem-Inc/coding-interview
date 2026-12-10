from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from api.models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "company", "name", "parent_category", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
        # DRF 3.14 は Meta.constraints の UniqueConstraint からバリデータを自動生成しないため、明示的に指定する。
        # 指定しないと重複時に IntegrityError となり、400 ではなく 500 が返る。
        validators = [
            UniqueTogetherValidator(
                queryset=Category.objects.all(),
                fields=["company", "name"],
                message="同じ企業内に同名のカテゴリがすでに存在します。",
            )
        ]

    def validate_company(self, company):
        # 企業を付け替えると親子関係が企業をまたいでしまうため、更新時の変更は許可しない。
        if self.instance is not None and company != self.instance.company:
            raise serializers.ValidationError("カテゴリの企業は変更できません。")
        return company

    def validate(self, attrs):
        company = attrs.get("company", getattr(self.instance, "company", None))
        if "parent_category" in attrs:
            parent_category = attrs["parent_category"]
        else:
            parent_category = getattr(self.instance, "parent_category", None)

        if parent_category is not None:
            self._validate_parent_category(company, parent_category)

        return attrs

    def _validate_parent_category(self, company, parent_category):
        if parent_category.company_id != company.pk:
            raise serializers.ValidationError({"parent_category": "親カテゴリには同じ企業のカテゴリを指定してください。"})

        if self.instance is None:
            return

        # 自分自身や自分の子孫を親に指定すると親子関係が循環するため、祖先をたどって確認する。
        ancestor = parent_category
        while ancestor is not None:
            if ancestor.pk == self.instance.pk:
                raise serializers.ValidationError({"parent_category": "自身または子孫のカテゴリを親カテゴリに指定することはできません。"})
            ancestor = ancestor.parent_category

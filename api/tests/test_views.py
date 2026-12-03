import uuid

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.models.category import Category
from api.models.company import Company


class CategoryViewTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name="企業A")
        self.other_company = Company.objects.create(name="企業B")
        self.parent = Category.objects.create(company=self.company, name="親カテゴリ")
        self.child = Category.objects.create(company=self.company, name="子カテゴリ", parent_category=self.parent)

    @staticmethod
    def list_url():
        return reverse("category-list")

    @staticmethod
    def detail_url(pk):
        return reverse("category-detail", args=[pk])

    def test_list(self):
        response = self.client.get(self.list_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [str(self.parent.id), str(self.child.id)])
        self.assertEqual(
            set(response.data[0].keys()),
            {"id", "company", "name", "parent_category", "created_at", "updated_at"},
        )

    def test_retrieve(self):
        response = self.client.get(self.detail_url(self.child.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.child.id))
        self.assertEqual(response.data["company"], self.company.id)
        self.assertEqual(response.data["name"], "子カテゴリ")
        self.assertEqual(response.data["parent_category"], self.parent.id)

    def test_retrieve_not_found(self):
        response = self.client.get(self.detail_url(uuid.uuid4()))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create(self):
        payload = {"company": str(self.company.id), "name": "新規カテゴリ", "parent_category": str(self.parent.id)}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Category.objects.get(id=response.data["id"])
        self.assertEqual(created.company, self.company)
        self.assertEqual(created.name, "新規カテゴリ")
        self.assertEqual(created.parent_category, self.parent)

    def test_create_without_parent_category(self):
        payload = {"company": str(self.company.id), "name": "ルートカテゴリ"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["parent_category"])

    def test_create_requires_company_and_name(self):
        response = self.client.post(self.list_url(), {}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company", response.data)
        self.assertIn("name", response.data)

    def test_create_rejects_blank_name(self):
        payload = {"company": str(self.company.id), "name": "   "}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_create_rejects_too_long_name(self):
        payload = {"company": str(self.company.id), "name": "a" * 256}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_create_rejects_nonexistent_company(self):
        payload = {"company": str(uuid.uuid4()), "name": "新規カテゴリ"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company", response.data)

    def test_create_rejects_duplicate_name_in_same_company(self):
        payload = {"company": str(self.company.id), "name": "親カテゴリ"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)

    def test_create_allows_same_name_in_other_company(self):
        payload = {"company": str(self.other_company.id), "name": "親カテゴリ"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_rejects_parent_category_of_other_company(self):
        other_parent = Category.objects.create(company=self.other_company, name="他社のカテゴリ")
        payload = {"company": str(self.company.id), "name": "新規カテゴリ", "parent_category": str(other_parent.id)}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update(self):
        payload = {"company": str(self.company.id), "name": "更新後のカテゴリ", "parent_category": None}

        response = self.client.put(self.detail_url(self.child.id), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "更新後のカテゴリ")
        self.assertIsNone(self.child.parent_category)

    def test_partial_update(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "部分更新"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "部分更新")
        self.assertEqual(self.child.parent_category, self.parent)

    def test_partial_update_keeps_own_name(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "子カテゴリ"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_rejects_duplicate_name_in_same_company(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "親カテゴリ"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)

    def test_update_rejects_company_change(self):
        response = self.client.patch(
            self.detail_url(self.child.id), {"company": str(self.other_company.id)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company", response.data)
        self.child.refresh_from_db()
        self.assertEqual(self.child.company, self.company)

    def test_update_rejects_self_as_parent_category(self):
        response = self.client.patch(
            self.detail_url(self.parent.id), {"parent_category": str(self.parent.id)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update_rejects_descendant_as_parent_category(self):
        grandchild = Category.objects.create(company=self.company, name="孫カテゴリ", parent_category=self.child)

        response = self.client.patch(
            self.detail_url(self.parent.id), {"parent_category": str(grandchild.id)}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)
        self.parent.refresh_from_db()
        self.assertIsNone(self.parent.parent_category)

    def test_update_not_found(self):
        response = self.client.patch(self.detail_url(uuid.uuid4()), {"name": "存在しない"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_destroy(self):
        response = self.client.delete(self.detail_url(self.child.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(id=self.child.id).exists())

    def test_destroy_parent_sets_children_parent_to_null(self):
        response = self.client.delete(self.detail_url(self.parent.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.child.refresh_from_db()
        self.assertIsNone(self.child.parent_category)

    def test_destroy_not_found(self):
        response = self.client.delete(self.detail_url(uuid.uuid4()))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

import uuid

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.models import Category, Company


class CategoryViewTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.company = Company.objects.create(name="テスト企業")
        cls.other_company = Company.objects.create(name="別の企業")
        cls.parent = Category.objects.create(company=cls.company, name="食品")
        cls.child = Category.objects.create(company=cls.company, name="野菜", parent_category=cls.parent)

    def list_url(self):
        return reverse("category-list")

    def detail_url(self, category_id):
        return reverse("category-detail", args=[category_id])

    def test_list(self):
        response = self.client.get(self.list_url())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([c["name"] for c in response.data], ["食品", "野菜"])
        self.assertEqual(set(response.data[0].keys()), {"id", "company", "name", "parent_category", "created_at", "updated_at"})

    def test_retrieve(self):
        response = self.client.get(self.detail_url(self.child.id))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.child.id))
        self.assertEqual(response.data["company"], self.company.id)
        self.assertEqual(response.data["name"], "野菜")
        self.assertEqual(response.data["parent_category"], self.parent.id)

    def test_retrieve_not_found(self):
        response = self.client.get(self.detail_url(uuid.uuid4()))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create(self):
        payload = {"company": str(self.company.id), "name": "果物", "parent_category": str(self.parent.id)}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Category.objects.get(id=response.data["id"])
        self.assertEqual(created.company, self.company)
        self.assertEqual(created.name, "果物")
        self.assertEqual(created.parent_category, self.parent)

    def test_create_without_parent_category(self):
        payload = {"company": str(self.company.id), "name": "日用品"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["parent_category"])

    def test_create_allows_same_name_in_other_company(self):
        payload = {"company": str(self.other_company.id), "name": "食品"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_rejects_missing_required_fields(self):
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
        payload = {"company": str(uuid.uuid4()), "name": "果物"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company", response.data)

    def test_create_rejects_duplicate_name_in_same_company(self):
        payload = {"company": str(self.company.id), "name": "食品"}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)
        self.assertEqual(Category.objects.filter(company=self.company, name="食品").count(), 1)

    def test_create_rejects_parent_category_of_other_company(self):
        other_parent = Category.objects.create(company=self.other_company, name="家電")
        payload = {"company": str(self.company.id), "name": "果物", "parent_category": str(other_parent.id)}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_create_rejects_nonexistent_parent_category(self):
        payload = {"company": str(self.company.id), "name": "果物", "parent_category": str(uuid.uuid4())}

        response = self.client.post(self.list_url(), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update(self):
        payload = {"company": str(self.company.id), "name": "葉物野菜", "parent_category": None}

        response = self.client.put(self.detail_url(self.child.id), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "葉物野菜")
        self.assertIsNone(self.child.parent_category)

    def test_partial_update(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "根菜"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "根菜")
        self.assertEqual(self.child.parent_category, self.parent)

    def test_partial_update_keeps_own_name(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "野菜"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_rejects_duplicate_name_in_same_company(self):
        response = self.client.patch(self.detail_url(self.child.id), {"name": "食品"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "野菜")

    def test_update_rejects_company_change(self):
        response = self.client.patch(self.detail_url(self.child.id), {"company": str(self.other_company.id)}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("company", response.data)

    def test_update_rejects_parent_category_of_other_company(self):
        other_parent = Category.objects.create(company=self.other_company, name="家電")

        response = self.client.patch(self.detail_url(self.child.id), {"parent_category": str(other_parent.id)}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update_rejects_self_as_parent_category(self):
        response = self.client.patch(self.detail_url(self.parent.id), {"parent_category": str(self.parent.id)}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update_rejects_descendant_as_parent_category(self):
        response = self.client.patch(self.detail_url(self.parent.id), {"parent_category": str(self.child.id)}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)
        self.parent.refresh_from_db()
        self.assertIsNone(self.parent.parent_category)

    def test_update_rejects_indirect_descendant_as_parent_category(self):
        grandchild = Category.objects.create(company=self.company, name="葉物", parent_category=self.child)

        response = self.client.patch(self.detail_url(self.parent.id), {"parent_category": str(grandchild.id)}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("parent_category", response.data)

    def test_update_not_found(self):
        response = self.client.patch(self.detail_url(uuid.uuid4()), {"name": "果物"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_destroy(self):
        response = self.client.delete(self.detail_url(self.child.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(id=self.child.id).exists())

    def test_destroy_parent_keeps_children(self):
        response = self.client.delete(self.detail_url(self.parent.id))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.child.refresh_from_db()
        self.assertIsNone(self.child.parent_category)

    def test_destroy_not_found(self):
        response = self.client.delete(self.detail_url(uuid.uuid4()))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

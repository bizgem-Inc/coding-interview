from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.models.category import Category
from api.models.company import Company


class CategoryViewTests(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(name="テスト企業")
        self.category = Category.objects.create(company=self.company, name="食品")
        self.list_url = reverse("category-list-create")
        self.detail_url = reverse("category-detail", args=[self.category.pk])

    def test_list(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in response.data], [str(self.category.pk)])

    def test_retrieve(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], str(self.category.pk))
        self.assertEqual(response.data["name"], "食品")
        self.assertEqual(response.data["company"], self.company.pk)
        self.assertIsNone(response.data["parent_category"])

    def test_create(self):
        payload = {"company": self.company.pk, "name": "飲料", "parent_category": self.category.pk}

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Category.objects.get(pk=response.data["id"])
        self.assertEqual(created.name, "飲料")
        self.assertEqual(created.company, self.company)
        self.assertEqual(created.parent_category_id, self.category.pk)

    def test_update(self):
        payload = {"company": self.company.pk, "name": "日用品"}

        response = self.client.put(self.detail_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.category.refresh_from_db()
        self.assertEqual(self.category.name, "日用品")

    def test_destroy(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Category.objects.filter(pk=self.category.pk).exists())
